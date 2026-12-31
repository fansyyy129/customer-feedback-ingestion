"""Read-only health monitor for the Apple App Store RSS ingestion pipeline.

Run: python AS_scripts/monitor_pipeline.py [--check-schedule] [--json]
No MySQL connection or third-party dependencies are required.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT / 'data' / 'logs'
RAW_DIR = ROOT / 'data' / 'raw'


def parse_time(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except ValueError:
        return None


def read_json(path):
    try:
        with path.open(encoding='utf-8') as stream:
            return json.load(stream)
    except (OSError, ValueError) as exc:
        raise ValueError(f'{path}: {exc}') from exc


def review_time(review):
    value = review.get('updated') if isinstance(review, dict) else None
    return parse_time(value.get('label')) if isinstance(value, dict) else None


def app_details(run_id):
    folder = RAW_DIR / str(run_id)
    result = {}
    if not folder.is_dir():
        return result
    for path in sorted(folder.glob('*_raw.json')):
        data = read_json(path)
        name = data.get('app_name') or path.name.removesuffix('_raw.json')
        reviews = data.get('reviews', [])
        if not isinstance(reviews, list):
            raise ValueError(f'{path}: reviews must be a list')
        dates = [dt for dt in (review_time(r) for r in reviews) if dt is not None]
        result[name] = {
            'count': len(reviews),
            'status': data.get('status', 'unknown'),
            'pages_collected': data.get('pages_collected'),
            'oldest_review_at': min(dates).isoformat() if dates else None,
            'newest_review_at': max(dates).isoformat() if dates else None,
        }
    return result


def load_recoveries(path):
    if not path.exists():
        return {}
    records = read_json(path)
    if not isinstance(records, list):
        raise ValueError('Recovery file must be a JSON list')
    result = {}
    for item in records:
        if not isinstance(item, dict) or not item.get('run_id'):
            raise ValueError('Each recovery record needs a run_id')
        if item.get('status') == 'recovered' and not parse_time(item.get('verified_at')):
            raise ValueError('Recovered records need a valid timezone-aware verified_at')
        result[item['run_id']] = item
    return result


def evaluate(logs, details, recoveries, now, args):
    alerts = []

    def add(level, code, message):
        alerts.append({'level': level, 'code': code, 'message': message})

    if not logs:
        add('CRITICAL', 'NO_RUNS', 'No pipeline JSON logs found.')
        return alerts

    latest = logs[-1]
    latest_id = latest.get('run_id')
    latest_time = parse_time(latest.get('finished_at')) or parse_time(latest.get('started_at'))
    if args.check_schedule:
        if not latest_time:
            add('WARNING', 'MISSING_TIMESTAMP', 'Latest run has no valid timestamp.')
        else:
            age = (now - latest_time).total_seconds() / 3600
            if age > args.expected_hours + args.grace_hours:
                add('CRITICAL', 'MISSED_RUN', f'Last run {age:.1f} hours ago; threshold {args.expected_hours + args.grace_hours:g} hours. Check whether the Mac was awake and logged in.')

    # Older failures remain visible as history, but cannot make the CURRENT
    # health critical when later full pipeline runs have succeeded.
    for index, run in enumerate(logs[max(0, len(logs) - args.history):], start=max(0, len(logs) - args.history)):
        rid = run.get('run_id') or '(unknown run)'
        status = run.get('pipeline_status')
        recovered = recoveries.get(rid, {}).get('status') == 'recovered'
        later_success = any(other.get('pipeline_status') == 'completed' for other in logs[index + 1:])
        if status == 'failed':
            stage = run.get('failed_stage') or 'unknown stage'
            error = run.get('error') or 'no error detail'
            if recovered:
                add('INFO', 'RECOVERED_RUN', f'{rid}: failed at {stage}; recovery separately verified. Original log remains failed.')
            elif later_success:
                add('INFO', 'HISTORICAL_FAILURE', f'{rid}: failed at {stage}: {error}. Later runs succeeded; this batch\'s recovery is NOT verified.')
            else:
                add('CRITICAL', 'FAILED_RUN', f'{rid}: failed at {stage}: {error}. No verified recovery or later successful pipeline run.')
        elif status == 'partial':
            add('WARNING' if not later_success else 'INFO', 'PARTIAL_RUN', f'{rid}: pipeline partially completed.')
        elif status != 'completed':
            add('WARNING', 'UNKNOWN_RUN_STATUS', f'{rid}: status {status!r}.')
        failures = (run.get('metrics') or {}).get('database_load_failures')
        if isinstance(failures, int) and failures > 0:
            add('INFO' if recovered or later_success else 'CRITICAL', 'DB_LOAD_FAILURES', f'{rid}: {failures} database load failures; historical={bool(recovered or later_success)}.')

    current = details.get(latest_id, {})
    if not current:
        add('WARNING', 'NO_APP_DETAILS', f'{latest_id}: no per-app raw JSON files; cannot evaluate app health.')
        return alerts

    previous = {}
    for run in logs[:-1]:
        if run.get('pipeline_status') not in ('completed', 'partial'):
            continue
        for app, info in details.get(run.get('run_id'), {}).items():
            if info['count'] > 0 and info['status'] == 'completed':
                previous.setdefault(app, []).append(info)

    max_pages = (latest.get('collection_summary') or {}).get('max_pages')
    for app, info in sorted(current.items()):
        count, status = info['count'], info['status']
        if status == 'failed':
            add('CRITICAL', 'APP_FAILED', f'{app}: collection failed.')
        elif status == 'partial':
            add('WARNING', 'APP_PARTIAL', f'{app}: collection partially completed.')
        if count == 0:
            add('WARNING', 'EMPTY_APP', f'{app}: zero reviews despite collection status {status!r}; check Apple RSS response.')

        history = previous.get(app, [])[-args.baseline_runs:]
        if count > 0 and len(history) >= args.min_baselines:
            baseline = median(h['count'] for h in history)
            if count < baseline * args.volume_ratio:
                add('WARNING', 'VOLUME_DROP', f'{app}: {count} reviews vs median baseline {baseline:g}; below {args.volume_ratio:.0%}.')

        capped = isinstance(max_pages, int) and max_pages > 0 and info.get('pages_collected') == max_pages and count >= max_pages * args.reviews_per_page
        if capped:
            # RSS returns newest reviews first. If the oldest review of the latest
            # batch is newer than the newest review of the preceding batch, the
            # retrieved windows do not overlap, suggesting a coverage gap.
            prior = history[-1] if history else None
            oldest = parse_time(info['oldest_review_at'])
            prior_newest = parse_time(prior['newest_review_at']) if prior else None
            if oldest and prior_newest:
                if oldest > prior_newest:
                    add('WARNING', 'COVERAGE_GAP', f'{app}: latest oldest review ({oldest.isoformat()}) is newer than prior newest ({prior_newest.isoformat()}); no timestamp overlap at {max_pages}-page cap. Review IDs and RSS ordering before concluding data loss.')
                else:
                    add('INFO', 'COVERAGE_CAP', f'{app}: filled {max_pages} pages ({count} reviews), but review timestamps overlap with prior run; no gap indicated by this check.')
            else:
                add('INFO', 'COVERAGE_CAP', f'{app}: filled {max_pages} pages ({count} reviews); insufficient prior timestamp data to assess coverage.')

    if not alerts:
        add('INFO', 'HEALTHY', 'No anomalies detected under configured checks.')
    return alerts


def main():
    parser = argparse.ArgumentParser(description='Read-only Apple RSS pipeline health monitoring.')
    parser.add_argument('--check-schedule', action='store_true', help='Check for missed runs when the Mac should be awake.')
    parser.add_argument('--expected-hours', type=float, default=12)
    parser.add_argument('--grace-hours', type=float, default=2)
    parser.add_argument('--volume-ratio', type=float, default=0.5)
    parser.add_argument('--baseline-runs', type=int, default=5)
    parser.add_argument('--min-baselines', type=int, default=2)
    parser.add_argument('--reviews-per-page', type=int, default=50)
    parser.add_argument('--history', type=int, default=5)
    parser.add_argument('--recovery-file', type=Path, default=LOG_DIR / 'ingestion_recoveries.json')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    if args.expected_hours <= 0 or args.grace_hours < 0 or not 0 < args.volume_ratio < 1 or min(args.baseline_runs, args.min_baselines, args.reviews_per_page, args.history) < 1:
        parser.error('Invalid monitoring threshold(s).')

    try:
        logs = []
        for path in LOG_DIR.glob('*_pipeline.json'):
            run = read_json(path)
            run['_log_file'] = path.name
            logs.append(run)
        logs.sort(key=lambda r: (r.get('started_at') or '', r['_log_file']))
        details = {r['run_id']: app_details(r['run_id']) for r in logs if r.get('run_id')}
        recoveries = load_recoveries(args.recovery_file)
        alerts = evaluate(logs, details, recoveries, datetime.now(timezone.utc), args)
    except (ValueError, OSError, TypeError) as exc:
        parser.exit(2, f'Monitoring input error: {exc}\n')

    latest = logs[-1] if logs else {}
    health = 'CRITICAL' if any(a['level'] == 'CRITICAL' for a in alerts) else 'WARNING' if any(a['level'] == 'WARNING' for a in alerts) else 'OK'
    report = {'health': health, 'latest_run_id': latest.get('run_id'), 'latest_pipeline_status': latest.get('pipeline_status'), 'apps': details.get(latest.get('run_id'), {}), 'alerts': alerts}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f'Pipeline health: {health}')
        print(f'Latest run: {report["latest_run_id"]} ({report["latest_pipeline_status"]})')
        for app, info in sorted(report['apps'].items()):
            print(f'  {app}: {info["count"]} reviews; collection={info["status"]}')
        for alert in alerts:
            print(f'[{alert["level"]}] {alert["code"]}: {alert["message"]}')
    return 2 if health == 'CRITICAL' else 1 if health == 'WARNING' else 0


if __name__ == '__main__':
    raise SystemExit(main())

# Apple App Store Pipeline Reliability & Health Monitoring

**Scope:** Spotify, Notion, Todoist (US App Store RSS)  
**Schedule:** macOS `launchd`, every 12 hours, 2 pages per app.

## Changes

- Added `AS_scripts/monitor_pipeline.py` to inspect pipeline logs and per-app raw files without changing the database. It reports failed/missed runs, empty responses, ingestion failures, and potential coverage gaps.
- Updated `AS_scripts/collect_reviews.py` to record `empty_pages` and set collection status to `failed` when no reviews are retrieved after empty pages/errors, or `partial` when some reviews are retrieved but pages are empty/errors occur. Normal live collection was tested; the revised empty-page classification has not yet been tested against a new live empty response.

## Current status

- **Dec 30, 2026, 10:33 UTC:** Unattended run retrieved 0 reviews for all three apps. Pipeline stopped at collection; monitor reported **CRITICAL**. Cause of empty RSS responses is unknown.
- **Dec 30, 2026, 16:15 UTC:** Manual full pipeline retrieved/processed **300**, inserted **101**, skipped **199** duplicates, with **0** database errors. Pipeline **completed**.
- **Dec 31, 2026, 00:12 UTC:** Subsequent unattended run retrieved/processed **300**, inserted **0**, skipped **300** duplicates, with **0** database errors. Pipeline **completed**; monitor reported **OK**. `launchctl` showed a 12-hour interval and last exit code 0.
- **Decision:** Keep the 12-hour interval and 2-page limit while observing more consecutive unattended runs. Earlier failed batches remain historical INFO; their individual recovery is not verified.

## Commands

```bash
cd ~/Projects/customer-feedback-ingestion
conda activate python01

# Check scheduled run and health
tail -50 data/logs/scheduler.stdout.log
launchctl print gui/$(id -u)/com.customerfeedback.apple-reviews | grep -E 'state =|runs =|last exit code|run interval'
python AS_scripts/monitor_pipeline.py --check-schedule

# Optional manual full-pipeline run
export MYSQL_PASSWORD="$(security find-generic-password -a "$USER" -s apple_reviews_mysql -w)"
python AS_scripts/run_pipeline.py --apps Spotify Notion Todoist --max-pages 2
```

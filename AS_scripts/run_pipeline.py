"""Run Apple RSS collection, preprocessing, and MySQL ingestion in sequence.

Run from the repository root. Requires MYSQL_PASSWORD in the environment.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "AS_scripts"
LOG_DIR = ROOT / "data" / "logs"


def run_stage(name, command, env):
    print(f"\n========== {name.upper()} ==========", flush=True)
    result = subprocess.run(
        command, cwd=ROOT, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        check=False,
    )
    print(result.stdout, end="" if result.stdout.endswith("\n") else "\n", flush=True)
    if result.returncode != 0:
        raise RuntimeError(f"{name} failed (exit code {result.returncode}): {result.stdout[-1000:]}")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description="Run the complete Apple review pipeline")
    parser.add_argument("--apps", nargs="+", help="App names or IDs (quote multiword names)")
    parser.add_argument("--max-pages", type=int, default=10)
    args = parser.parse_args()
    if args.max_pages < 1:
        parser.error("--max-pages must be at least 1")

    started = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()
    run_id = None
    stage = "collection"
    error = None
    collection_status = None
    summary = None
    stage_outputs = {}
    metrics = {"reviews_retrieved": 0, "reviews_processed": None, "reviews_inserted": None, "reviews_skipped_duplicate": None, "database_load_failures": None}
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    try:
        command = [sys.executable, str(SCRIPTS / "collect_reviews.py"),
                   "--max-pages", str(args.max_pages)]
        if args.apps:
            command.extend(["--apps", *args.apps])

        # Collect may return a partial/failed status with exit code 0.
        # Capture its run ID even if a later stage fails.
        output = run_stage("collection", command, os.environ.copy())
        match = re.search(r"^Run ID:\s*(\S+)\s*$", output, re.MULTILINE)
        if not match:
            raise RuntimeError("Collection output did not contain a Run ID")
        run_id = match.group(1)
        summary_path = ROOT / "data" / "raw" / run_id / "collection_summary.json"
        if not summary_path.is_file():
            raise RuntimeError(f"Missing collection summary: {summary_path}")
        with summary_path.open(encoding="utf-8") as f:
            summary = json.load(f)
        if summary.get("run_id") != run_id:
            raise RuntimeError("Collection summary run ID mismatch")
        collection_status = summary.get("status")
        metrics["reviews_retrieved"] = summary.get("reviews_retrieved", 0)
        if collection_status not in ("completed", "partial", "failed"):
            raise RuntimeError(f"Invalid collection status: {collection_status!r}")
        if collection_status == "failed" or summary.get("reviews_retrieved", 0) == 0:
            raise RuntimeError("No usable reviews collected; skipping preprocessing and ingestion")

        stage = "preprocessing"
        preprocess_output = run_stage(stage, [sys.executable, str(SCRIPTS / "preprocess_reviews.py"),
                          "--batch", run_id], os.environ.copy())
        stage_outputs[stage] = preprocess_output
        match = re.search(r"^Processed reviews:\s*(\d+)\s*$", preprocess_output, re.MULTILINE)
        if not match:
            raise RuntimeError("Preprocessing count missing from output")
        metrics["reviews_processed"] = int(match.group(1))
        if metrics["reviews_processed"] == 0:
            raise RuntimeError("No valid reviews after preprocessing")

        stage = "database_ingestion"
        if not os.environ.get("MYSQL_PASSWORD"):
            raise RuntimeError("MYSQL_PASSWORD is not set in this terminal")
        ingestion_output = run_stage(stage, [sys.executable, str(SCRIPTS / "load_mysql.py"),
                          "--batch", run_id], os.environ.copy())
        stage_outputs[stage] = ingestion_output
        for label, key in [("New reviews inserted", "reviews_inserted"),
                           ("Existing reviews skipped (duplicate IDs)", "reviews_skipped_duplicate"),
                           ("Database load failures", "database_load_failures")]:
            match = re.search(r"^" + re.escape(label) + r":\s*(\d+)\s*$", ingestion_output, re.MULTILINE)
            if not match:
                raise RuntimeError(f"Missing ingestion metric: {label}")
            metrics[key] = int(match.group(1))
        if metrics["reviews_inserted"] + metrics["reviews_skipped_duplicate"] != metrics["reviews_processed"]:
            raise RuntimeError("Ingestion counts do not reconcile with processed reviews")
        pipeline_status = "completed" if collection_status == "completed" else "partial"
    except Exception as exc:
        error = f"{stage}: {exc}"
        pipeline_status = "failed"
        print(f"\nPIPELINE ERROR: {error}", file=sys.stderr, flush=True)
    finally:
        finished_at = datetime.now(timezone.utc).isoformat()
        log = {
            "run_id": run_id,
            "started_at": started_at,
            "finished_at": finished_at,
            "duration_seconds": round(time.monotonic() - started, 2),
            "pipeline_status": pipeline_status,
            "collection_status": collection_status,
            "failed_stage": stage if error else None,
            "error": error,
            "collection_summary": summary,
            "metrics": metrics,
            "errors": (summary or {}).get("errors", []) + ([error] if error else []),
        }
        log_name = f"{run_id or datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')}_pipeline.json"
        log_path = LOG_DIR / log_name
        with log_path.open("w", encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, indent=2)
        print(f"\nPipeline status: {pipeline_status}")
        print("Pipeline metrics:", metrics)
        print(f"Pipeline duration: {log['duration_seconds']} seconds")
        print(f"Pipeline log: {log_path.relative_to(ROOT)}")

    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main())

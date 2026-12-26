# Apple App Store Review Ingestion

## Status

The pipeline connects Apple App Store RSS collection, preprocessing, and MySQL ingestion in one run. The pilot uses **Spotify, Notion, and Todoist**, with up to **2 RSS pages per app**, and records results in `data/logs/<run_id>_pipeline.json`.

A **12-hour macOS `launchd` schedule is configured**, and the pipeline has run successfully when manually triggered through `launchd`. However, **unattended scheduled execution has not been verified**: I am currently away from home and cannot reliably keep my MacBook plugged in and awake. No new overnight run was recorded after the computer slept.

### Observed runs

| Run (US Eastern) | Reviews collected / processed | New inserted | Duplicates skipped | Result |
|---|---:|---:|---:|---|
| Dec 25, 3:18 PM — 3 apps | 300 / 300 | 0 | 300 | Completed |
| Dec 26, 1:26 PM — 3 apps | 200 / 200 | 101 | 99 | Completed |
| Dec 26, 1:33 PM — Todoist only | 100 / 100 | 1 | 99 | Collection and preprocessing succeeded; database loading completed separately after restoring the password |

All reported database loads above had **0 database load failures**. The final Todoist pipeline log remains `failed` because its initial database stage lacked `MYSQL_PASSWORD`; the later manual load succeeded.

## How to run

From the repository root, activate the existing Conda environment and retrieve the MySQL password from macOS Keychain **in the same terminal session**:

```bash
conda activate python01
cd /path/to/customer-feedback-ingestion
export MYSQL_PASSWORD="$(security find-generic-password -a "$USER" -s apple_reviews_mysql -w)"
python AS_scripts/run_pipeline.py --apps Spotify Notion Todoist --max-pages 2
```

The Keychain command assumes the `apple_reviews_mysql` item was already saved for the current macOS user. Do not commit passwords or put them directly in source code. A new terminal needs a new `export`.

To run only one app:

```bash
python AS_scripts/run_pipeline.py --apps Todoist --max-pages 2
```

To manually trigger the **installed** `launchd` job (which retrieves the password through its runner script):

```bash
launchctl kickstart -k gui/$(id -u)/com.customerfeedback.apple-reviews
```

Inspect the latest pipeline result and scheduler output:

```bash
cat "$(ls -t data/logs/*_pipeline.json | head -1)"
tail -40 data/logs/scheduler.stdout.log
```

If collection/preprocessing succeeded but loading failed because the password was missing, export the password as above and recover the existing batch **without recollecting**:

```bash
python AS_scripts/load_mysql.py --batch <run_id>
```

This recovery does not retroactively change the original pipeline log's status.

## Issue observed: Todoist empty RSS page

On Dec 26, the three-app run returned **0 Todoist reviews**, despite reporting collection `completed`. A direct RSS check showed **HTTP 200 with no `feed.entry` on page 1**, while **page 2 returned 50 valid reviews**. The collector previously stopped at the first empty page (`break`); it was changed to **continue to the next page** (`continue`).

A subsequent Todoist-only run retrieved 100 reviews (50 from each page), and 1 was newly inserted after manual database recovery. **This confirms that Todoist collection recovered, but does not independently validate the empty-page fallback**, because page 1 was no longer empty during the retest. An empty response with HTTP 200 can still be labeled `completed`, so that status should not be interpreted as proof of complete coverage.

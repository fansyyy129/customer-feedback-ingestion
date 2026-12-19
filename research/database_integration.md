# Apple App Store Review Database Integration

## Overview

Implemented a reusable Python-to-MySQL ingestion workflow for processed Apple App Store reviews. The pilot uses three existing MySQL tables: `apps`, `collection_runs`, and `reviews`. Automated scheduling is not included.

## Implementation

- **Batch selection:** 

`AS_scripts/preprocess_reviews.py` accepts `--batch <batch_id>` to process a specified folder under `data/raw/`. Without the argument, it continues to use the latest batch.

- **Preprocessing:** 

Validates ratings and timestamps, normalizes Unicode text, retains multilingual reviews, and deduplicates by `(app_id, review_id)` rather than by review text. Outputs `data/reviews_cleaned.csv`.

- **Database ingestion:** 

`AS_scripts/load_mysql.py --batch <batch_id>` connects to `apple_reviews_db`, loads app metadata, records the collection run, and inserts processed reviews.

- **Duplicate handling:** 

Existing review keys are skipped during ingestion. Their original `first_run_id` is not overwritten; new reviews receive the current batch ID. Each distinct collection batch is recorded independently in `collection_runs`.

- **Transaction handling:** Database changes are committed on success and rolled back if ingestion raises an error.

## Validation Results

| Test | Observed result | Status |
|---|---|---|
| Preprocess original batch `20261211_014459_962897` | 6,000 input → 6,000 processed | Passed |
| Initial database ingestion | 6,000 new reviews inserted | Passed |
| Reimport same batch | 0 inserted; 6,000 existing reviews skipped | Passed |
| Mixed batch `test_batch_002` | 3 processed; 2 inserted; 1 existing review skipped | Passed |
| Existing review provenance | Review `14887749794` retained original `first_run_id` | Passed |
| New review provenance | Two test reviews linked to `test_batch_002` | Passed |
| Data integrity | All five error-count checks returned 0 (The integrity checks covered duplicate review keys, invalid ratings, missing app references, missing collection-run references, and missing required review fields. A sixth query verified counts grouped by `first_run_id`.) | Passed |

**Database state immediately after the mixed-batch test (before cleanup):**

| Table | Records |
|---|---:|
| `apps` | 15 |
| `collection_runs` | 2 |
| `reviews` | 6,002 |


## Usage

```bash
python AS_scripts/preprocess_reviews.py --batch 20261211_014459_962897
python AS_scripts/load_mysql.py --batch 20261211_014459_962897
```



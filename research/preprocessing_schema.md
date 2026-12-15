# Apple App Store Review Preprocessing & Database Schema

## Overview

This pilot uses **6,000 reviews from 15 apps across five categories**. Preprocessing is implemented in `AS_scripts/preprocess_reviews.py`, producing a local `data/reviews_cleaned.csv`. The initial database schema is defined in `database/schema.sql` and has been created in **MySQL 8.0**. Reviews have **not** been imported into MySQL.

## Preprocessing

| Task | Implementation |
|---|---|
| Ratings | Convert to integers (1–5); reject invalid values. |
| Timestamps | Parse and standardize to UTC. |
| Text | Normalize Unicode (NFC) and line endings; preserve original wording, punctuation, and emoji. |
| Missing data | Reject records missing essential IDs, valid ratings/dates, or review text; retain optional missing values as null. |
| Duplicates | Deduplicate by `(app_id, review_id)`, not by identical review text. |
| Language | Detect language; label uncertain cases `unknown` and retain non-English reviews. |
| Provenance | Preserve `app_id`, `review_id`, and `first_run_id`. |

**Result:** 6,000 input → **6,000 processed reviews**; zero duplicate review IDs or invalid ratings/dates; one missing app version retained as null. The 37 repeated-text occurrences identified in EDA were not removed.

## MySQL Schema

| Table | Key fields | Purpose |
|---|---|---|
| `apps` | `app_id` (PK), `app_name`, `category`, `store_country` | App metadata |
| `collection_runs` | `run_id` (PK), `source`, `store_country`, `started_at`, `completed_at`, `status` | Collection provenance |
| `reviews` | `(app_id, review_id)` (composite PK), `first_run_id` (FK), `rating`, `review_title`, `review_text`, `review_date`, `app_version`, `language` | Standardized reviews |

**Relationships:** `apps` 1:N `reviews`; `collection_runs` 1:N `reviews`. The `reviews.app_id` and `reviews.first_run_id` fields are foreign keys. Ratings are constrained to 1–5, and `utf8mb4` supports multilingual content.

Each review is stored once, linked to the run in which it was first observed. Later runs can skip existing review IDs; tracking every repeated appearance would require an additional junction table if needed in the future.

## Status and Next Steps

- **Completed:** preprocessing script, cleaned CSV, and three MySQL tables.
- **Not implemented:** database import, scheduling, or automated ingestion.

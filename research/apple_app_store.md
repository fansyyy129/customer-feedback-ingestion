# Apple App Store — Review Retrieval Feasibility

## Method
Tested Apple's publicly accessible customer-reviews RSS JSON feed via Python `requests` (US storefront, newest-first), without login. Apps: Spotify (Music, `324684580`), Amazon Shopping (Shopping, `297606951`), and Notion (Productivity, `1232780281`). An initial test with the unofficial `app-store-scraper` library returned zero reviews; direct RSS requests worked.

## Observed Results

| App | HTTP status | Reviews on page 1 | Review text and metadata |
|---|---|---|---|
| Spotify | 200 | 50 | Retrieved |
| Amazon Shopping | 200 | 50 | Retrieved |
| Notion | 200 | 50 | Retrieved |

The feed exposed 11 top-level review fields: `author`, `updated`, `im:rating`, `im:version`, `id`, `title`, `content`, `link`, `im:voteSum`, `im:contentType`, `im:voteCount`. Retrieved text ranged from brief ratings to detailed complaints about Amazon order history/search and Notion iPad editing and font size—useful for sentiment and topic analysis.

**Repeatability:** Manually rerunning the script returned 50 reviews per app again, with the same displayed samples in this short test.

**Pagination:** For Spotify, page 1 and page 2 each returned 50 reviews (HTTP 200). Their first review IDs differed (`14868013404` vs. `14867683122`), demonstrating distinct page responses. Full cross-page deduplication and maximum page depth were not tested.

## Limitations and Assessment
- This is a small-scale accessibility test, **not** a production-scale reliability or completeness assessment.
- The public RSS feed is **not equivalent to an approved commercial ingestion API**. Automated collection, retention, redistribution, and commercial use require review of applicable Apple terms and permissions.
- Long-term repeatability, rate limits, maximum pagination depth, and full text fidelity against the store UI remain unverified.

**Conclusion:** Technically promising for extracting structured, useful customer feedback. Validate permitted use and operational limits before production adoption.

**Test script:** [`tests/test_apple_store.py`](../tests/test_apple_store.py).

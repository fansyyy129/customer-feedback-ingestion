# Google Play — Initial Review Retrieval Feasibility

## Method
- **Tool:** `google-play-scraper` (community-maintained Python library; **not** an official Google API).
- **Test setup:** macOS, Python 3.12 / Conda; `lang="en"`, `country="us"`, newest-first, 5 reviews per app.
- **Scope:** Small practical retrieval test, not a production ingestion pipeline.

## Observed Results

| App | Category | App metadata | Review text | Rating / date / version |
|---|---|---|---|---|
| Spotify (`com.spotify.music`) | Music | Retrieved | 5 returned | Retrieved |
| Amazon Shopping (`com.amazon.mShop.android.shopping`) | Shopping | Retrieved | 5 returned | Retrieved; one version was `None` |
| Notion (`notion.id`) | Productivity | Retrieved | 5 returned | Retrieved |

The returned review objects exposed 11 keys: `reviewId`, `userName`, `userImage`, `content`, `score`, `thumbsUpCount`, `reviewCreatedVersion`, `at`, `replyContent`, `repliedAt`, and `appVersion`.

**Useful text:** Retrieved comments ranged from emoji-only feedback to longer, issue-specific reviews (e.g., ads, crashes, shopping lists, app performance). A Spanish-language review appeared despite `lang="en"`; language filtering is not guaranteed.

**Repeatability:** Manual reruns succeeded and previously observed reviews could be retrieved again. Since the newest-first feed changes, the exact five reviews need not remain identical.

## Limitations and Recommendation
- This was a small technical test: **3 apps × 5 requested reviews**. Pagination, high-volume retrieval, long-term stability, and comparison against the original store interface were **not** validated.
- Metadata keys do not guarantee populated values (e.g., `appVersion=None`).
- The library is unofficial. Technical accessibility **does not establish authorization** for automated commercial collection or reuse. Applicable terms and an approved access route require confirmation.

**Assessment:** Promising for further evaluation of review-text analytics, but **not yet approved or validated for production ingestion**. Compare with Apple App Store and confirm permitted access before recommending implementation.

**Reproducible test:** [`tests/test_google_play.py`](../tests/test_google_play.py).

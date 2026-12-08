# customer-feedback-ingestion

Data source feasibility assessment and ingestion research for customer feedback analytics.

## Research Documentation

- [Amazon Feasibility Assessment](research/amazon.md)
- [Reddit Feasibility Assessment](research/reddit.md)
- [Yelp Feasibility Assessment](research/yelp.md)
- [Google Play – Initial Review Retrieval Test](research/google_play.md)
- [Apple App Store – Initial Review Retrieval Test](research/apple_app_store.md)
- **[Google Play vs. Apple App Store – Final Comparison & Recommendation](research/google_apple_comparison.md)**

## Python Test Scripts

**Initial Feasibility Tests**
- [Google Play Initial Test](tests/test_google_play.py)
- [Apple App Store Initial Test](tests/test_apple_store.py)

**Extended Comparison Tests**
- [Google Play Comparison Test](tests/test_more_google_play.py)
- [Apple App Store Comparison Test](tests/test_more_apple_store.py)

### Setup

Install dependencies:

`python -m pip install -r requirements.txt`

Run the comparison tests from the repository root:

`python tests/test_more_google_play.py`

`python tests/test_more_apple_store.py`

## Comparison Summary

We tested Spotify, Amazon Shopping, and Notion across Google Play and Apple App Store, retrieving 400 reviews per application per platform (2,400 reviews total).

| Metric | Google Play | Apple App Store |
|---|---|---|
| Reviews Retrieved | 1,200 | 1,200 |
| Duplicate Review IDs | 0 | 0 |
| Missing Review Text | 0 | 0 |
| Missing App Version | 184 | 0 |
| Reviews with ≥10 Words | 589 (49.1%) | 897 (74.8%) |

**Recommendation:** Apple App Store is the preferred primary working source for the Phase I ingestion prototype, based on the observed metadata completeness, feedback richness, and successful page-based retrieval.

See the [final comparison report](research/google_apple_comparison.md) for detailed findings and limitations.

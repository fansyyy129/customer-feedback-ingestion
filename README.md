# customer-feedback-ingestion
Data source feasibility assessment and ingestion research for customer feedback analytics

## Research Documentation

- [Amazon Feasibility Assessment](research/amazon.md)
- [Reddit Feasibility Assessment](research/reddit.md)
- [Yelp Feasibility Assessment](research/yelp.md)
- [Google Play — Initial Review Retrieval Test](research/google_play.md)
- [Apple App Store — Review Retrieval Test](research/apple_app_store.md)

## Google Play Test

- [Google Play Python test script](tests/test_google_play.py)
- [Apple App Store Python test script](tests/test_apple_store.py)
- Install dependency: `python -m pip install -r requirements.txt`
- Run from repository root: `python tests/test_google_play.py` or `python tests/test_apple_store.py`
- This test uses an unofficial library and makes live requests. Run only where permitted; do not publish raw review dumps.

## Next Steps

- Compare Google Play with Apple App Store review access.
- Confirm authorized data access and usage terms before any production ingestion.

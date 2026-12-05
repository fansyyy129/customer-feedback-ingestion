"""Small Google Play review retrieval feasibility test.

Uses an unofficial community library. Run only where permitted by
applicable terms and authorization. Prints public review text locally;
do not commit raw user review dumps or user identifiers.
"""
from google_play_scraper import app, reviews, Sort

APPS = [
    ("Spotify", "Music", "com.spotify.music"),
    ("Amazon Shopping", "Shopping", "com.amazon.mShop.android.shopping"),
    ("Notion", "Productivity", "notion.id"),
]

for label, category, package_id in APPS:
    print(f"\n=== {label} ({category}) ===")
    app_info = app(package_id, lang="en", country="us")
    print("App Name:", app_info["title"])
    print("Rating:", app_info["score"])
    print("Review Count:", app_info["reviews"])

    result, continuation_token = reviews(
        package_id, lang="en", country="us",
        sort=Sort.NEWEST, count=5
    )
    print("Retrieved Reviews:", len(result))
    for review in result:
        print("Rating:", review["score"])
        print("Date:", review["at"])
        print("Review:", review["content"])
        print("App Version:", review["appVersion"])
        print("-" * 50)
    print("Available Fields:", list(result[0].keys()) if result else [])

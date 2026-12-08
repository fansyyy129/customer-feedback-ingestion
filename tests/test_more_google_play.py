
from google_play_scraper import reviews, Sort

# Spotify
spotify1, spotify_token = reviews(
    "com.spotify.music",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=200)
spotify2, spotify_token2 = reviews(
    "com.spotify.music",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=200,
    continuation_token=spotify_token)
spotify_ids1 = set(r["reviewId"] for r in spotify1)
spotify_ids2 = set(r["reviewId"] for r in spotify2)
print("\n=== Spotify ===")
print("First batch:", len(spotify1))
print("Second batch:", len(spotify2))
print("Overlapping IDs:", len(spotify_ids1 & spotify_ids2))
print("Total unique reviews:", len(spotify_ids1 | spotify_ids2))
print("Next token available:", spotify_token2 is not None)


# Amazon
amazon1, amazon_token = reviews(
    "com.amazon.mShop.android.shopping",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=200)
amazon2, amazon_token2 = reviews(
    "com.amazon.mShop.android.shopping",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=200,
    continuation_token=amazon_token)
amazon_ids1 = set(r["reviewId"] for r in amazon1)
amazon_ids2 = set(r["reviewId"] for r in amazon2)
print("\n=== Amazon Shopping ===")
print("First batch:", len(amazon1))
print("Second batch:", len(amazon2))
print("Overlapping IDs:", len(amazon_ids1 & amazon_ids2))
print("Total unique reviews:", len(amazon_ids1 | amazon_ids2))
print("Next token available:", amazon_token2 is not None)


# Notion
notion1, notion_token = reviews(
    "notion.id",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=200)
notion2, notion_token2 = reviews(
    "notion.id",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=200,
    continuation_token=notion_token)
notion_ids1 = set(r["reviewId"] for r in notion1)
notion_ids2 = set(r["reviewId"] for r in notion2)
print("\n=== Notion ===")
print("First batch:", len(notion1))
print("Second batch:", len(notion2))
print("Overlapping IDs:", len(notion_ids1 & notion_ids2))
print("Total unique reviews:", len(notion_ids1 | notion_ids2))
print("Next token available:", notion_token2 is not None)


# Data quality
def check_quality(name, reviews_data):
    total = len(reviews_data)
    missing_text = sum(not r.get("content") for r in reviews_data)
    missing_version = sum(not r.get("appVersion") for r in reviews_data)
    meaningful_text = sum(len((r.get("content") or "").split()) >= 10 for r in reviews_data)

    print(f"\n=== {name} Data Quality ===")
    print("Total reviews:", total)
    print("Missing text:", missing_text)
    print("Missing app version:", missing_version)
    print("Reviews with >=10 words:", meaningful_text)


check_quality("Spotify", spotify1 + spotify2)
check_quality("Amazon Shopping", amazon1 + amazon2)
check_quality("Notion", notion1 + notion2)

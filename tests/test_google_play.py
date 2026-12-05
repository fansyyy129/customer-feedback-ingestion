from google_play_scraper import app
from google_play_scraper import reviews, Sort

# ========================================
# Test 1: Spotify
# Category: Music
# ========================================
app_info = app(
    "com.spotify.music",
    lang="en",
    country="us"
)

print("App Name:", app_info["title"])
print("Rating:", app_info["score"])
print("Review Count:", app_info["reviews"])

result, continuation_token = reviews(
    "com.spotify.music",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=5)
for review in result:
    print("Rating:", review["score"])
    print("Date:", review["at"])
    print("Review:", review["content"])
    print("App Version:", review["appVersion"])
    print("-" * 50)

print("Available Fields:", list(result[0].keys()))

# ========================================
# Test 2: Amazon Shopping
# Category: Shopping
# ========================================

amazon_info = app(
    "com.amazon.mShop.android.shopping",
    lang="en",
    country="us")

print("App Name:", amazon_info["title"])
print("Rating:", amazon_info["score"])
print("Review Count:", amazon_info["reviews"])

amazon_reviews, amazon_token = reviews(
    "com.amazon.mShop.android.shopping",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=5)

for review in amazon_reviews:
    print("Rating:", review["score"])
    print("Date:", review["at"])
    print("Review:", review["content"])
    print("App Version:", review["appVersion"])
    print("-" * 50)

print("Available Fields:", list(amazon_reviews[0].keys()))

# ========================================
# Test 3: Notion
# Category: Productivity
# ========================================

notion_info = app(
    "notion.id",
    lang="en",
    country="us")

print("App Name:", notion_info["title"])
print("Rating:", notion_info["score"])
print("Review Count:", notion_info["reviews"])

notion_reviews, notion_token = reviews(
    "notion.id",
    lang="en",
    country="us",
    sort=Sort.NEWEST,
    count=5
)

for review in notion_reviews:
    print("Rating:", review["score"])
    print("Date:", review["at"])
    print("Review:", review["content"])
    print("App Version:", review["appVersion"])
    print("-" * 50)

print("Available Fields:", list(notion_reviews[0].keys()))
import requests


# Fetch reviews from Apple App Store RSS
def fetch_reviews(app_id, page):
    url = (f"https://itunes.apple.com/us/rss/customerreviews/"
           f"page={page}/id={app_id}/sortby=mostrecent/json")
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.json().get("feed", {}).get("entry", [])


# Fetch up to 8 pages (approximately 400 reviews)
def fetch_multiple_pages(app_id):
    all_reviews = []
    for page in range(1, 9):
        reviews = fetch_reviews(app_id, page)
        print(f"Page {page}: {len(reviews)} reviews")
        all_reviews.extend(reviews)
    return all_reviews


# Check pagination and duplicate IDs
def check_pagination(name, reviews_data):
    ids = [r.get("id", {}).get("label") for r in reviews_data]
    print(f"\n=== {name} Pagination ===")
    print("Total reviews:", len(reviews_data))
    print("Unique review IDs:", len(set(ids)))
    print("Duplicate IDs:", len(ids) - len(set(ids)))


# Check data quality
def check_quality(name, reviews_data):
    total = len(reviews_data)
    missing_text = sum(not r.get("content", {}).get("label") for r in reviews_data)
    missing_version = sum(not r.get("im:version", {}).get("label") for r in reviews_data)
    meaningful_text = sum(len((r.get("content", {}).get("label") or "").split()) >= 10 for r in reviews_data)
    print(f"\n=== {name} Data Quality ===")
    print("Total reviews:", total)
    print("Missing text:", missing_text)
    print("Missing app version:", missing_version)
    print("Reviews with >=10 words:", meaningful_text)


# Spotify
print("\n=== Spotify ===")
spotify = fetch_multiple_pages(324684580)
check_pagination("Spotify", spotify)
check_quality("Spotify", spotify)


# Amazon Shopping
print("\n=== Amazon Shopping ===")
amazon = fetch_multiple_pages(297606951)
check_pagination("Amazon Shopping", amazon)
check_quality("Amazon Shopping", amazon)


# Notion
print("\n=== Notion ===")
notion = fetch_multiple_pages(1232780281)
check_pagination("Notion", notion)
check_quality("Notion", notion)

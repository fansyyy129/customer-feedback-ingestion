import requests
# ========================================
# Test 1: Spotify
# Category: Music
# ========================================
url = "https://itunes.apple.com/us/rss/customerreviews/page=1/id=324684580/sortby=mostrecent/json"

response = requests.get(url, timeout=15)

print("Status:", response.status_code)
print("Content Type:", response.headers.get("Content-Type"))
print("Response:", response.text[:500])

data = response.json()

entries = data.get("feed", {}).get("entry", [])

print("Number of reviews:", len(entries))

if entries:
    print("Available fields:", list(entries[0].keys()))
    print("First review:", entries[0])


review = entries[0]

print("Rating:", review.get("im:rating", {}).get("label"))
print("Date:", review.get("updated", {}).get("label"))
print("Version:", review.get("im:version", {}).get("label"))
print("Title:", review.get("title", {}).get("label"))
print("Review:", review.get("content", {}).get("label"))

# ========================================
# Test 2: Amazon Shopping
# Category: Shopping
# ========================================

url = "https://itunes.apple.com/us/rss/customerreviews/page=1/id=297606951/sortby=mostrecent/json"

response = requests.get(url, timeout=15)
entries = response.json().get("feed", {}).get("entry", [])

print("Status:", response.status_code)
print("Number of reviews:", len(entries))

for review in entries[:5]:
    print("Rating:", review.get("im:rating", {}).get("label"))
    print("Date:", review.get("updated", {}).get("label"))
    print("Version:", review.get("im:version", {}).get("label"))
    print("Review:", review.get("content", {}).get("label"))
    print("-" * 50)

# ========================================
# Test 3: Notion
# Category: Productivity
# ========================================

url = "https://itunes.apple.com/us/rss/customerreviews/page=1/id=1232780281/sortby=mostrecent/json"

response = requests.get(url, timeout=15)
print("Status:", response.status_code)

entries = response.json().get("feed", {}).get("entry", [])
print("Number of reviews:", len(entries))

for review in entries[:5]:
    print("Rating:", review.get("im:rating", {}).get("label"))
    print("Date:", review.get("updated", {}).get("label"))
    print("Version:", review.get("im:version", {}).get("label"))
    print("Title:", review.get("title", {}).get("label"))
    print("Review:", review.get("content", {}).get("label"))
    print("-" * 50)
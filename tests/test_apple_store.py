"""Small-scale Apple App Store RSS review retrieval feasibility test.

Uses Apple's publicly accessible RSS JSON feed. Accessibility does not
establish permission for automated commercial collection or reuse.
Do not commit raw review dumps or reviewer identifiers.
"""
import requests

APPS = [
    ("Spotify", "Music", 324684580),
    ("Amazon Shopping", "Shopping", 297606951),
    ("Notion", "Productivity", 1232780281),
]


def fetch_reviews(app_id, page=1):
    url = (
        f"https://itunes.apple.com/us/rss/customerreviews/"
        f"page={page}/id={app_id}/sortby=mostrecent/json"
    )
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.json().get("feed", {}).get("entry", [])


for name, category, app_id in APPS:
    print(f"\n=== {name} ({category}) ===")
    entries = fetch_reviews(app_id)
    print("Page 1 reviews:", len(entries))
    if entries:
        print("Available fields:", list(entries[0].keys()))
    for entry in entries[:5]:
        for label, key in [
            ("Rating", "im:rating"),
            ("Date", "updated"),
            ("Version", "im:version"),
            ("Title", "title"),
            ("Review", "content"),
        ]:
            print(f"{label}:", entry.get(key, {}).get("label"))
        print("-" * 40)

print("\n=== Spotify pagination check ===")
for page in (1, 2):
    entries = fetch_reviews(324684580, page)
    print("Page:", page, "Reviews:", len(entries))
    print("First review ID:", entries[0]["id"]["label"] if entries else None)


import csv
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

CATALOG = Path("data/app_catalog.csv")
TARGET_PER_APP = 400
MAX_PAGES = 10
DELAY_SECONDS = 1

RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
OUTPUT_DIR = Path("data/raw") / RUN_ID


def fetch_page(app_id, page):
    url = (
        "https://itunes.apple.com/us/rss/"
        f"customerreviews/page={page}/"
        f"id={app_id}/sortby=mostrecent/json"
    )

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    entries = response.json().get("feed", {}).get("entry", [])

    if isinstance(entries, dict):
        entries = [entries]

    return [
        entry for entry in entries
        if isinstance(entry, dict) and "im:rating" in entry
    ]


def collect_app(app_name, app_id, category):
    reviews = []
    seen_ids = set()
    pages_collected = 0

    print(f"\n=== {app_name} ({category}) ===")

    for page in range(1, MAX_PAGES + 1):
        if len(reviews) >= TARGET_PER_APP:
            break

        try:
            entries = fetch_page(app_id, page)
        except (requests.RequestException, ValueError) as error:
            print(f"Page {page} failed: {error}")
            break

        if not entries:
            print(f"Page {page}: no reviews returned")
            break

        pages_collected += 1
        added = 0

        for review in entries:
            review_id = review.get("id", {}).get("label")

            if not review_id or review_id in seen_ids:
                continue

            seen_ids.add(review_id)
            reviews.append(review)
            added += 1

            if len(reviews) == TARGET_PER_APP:
                break

        print(
            f"Page {page}: {len(entries)} fetched, "
            f"{added} added, total {len(reviews)}"
        )

        if len(reviews) < TARGET_PER_APP:
            time.sleep(DELAY_SECONDS)

    result = {
        "app_name": app_name,
        "app_id": app_id,
        "category": category,
        "country": "us",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "pages_collected": pages_collected,
        "total_reviews": len(reviews),
        "reviews": reviews,
    }

    output_file = OUTPUT_DIR / f"{app_name}_raw.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)

    print(f"Saved: {output_file}")
    return len(reviews)


def main():
    if not CATALOG.exists():
        raise FileNotFoundError(
            "Run collection_plan.py first."
        )

    with open(CATALOG, newline="", encoding="utf-8") as file:
        apps = list(csv.DictReader(file))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=False)

    total = 0
    category_totals = Counter()
    incomplete = []

    print("=== Apple App Store Collection ===")
    print("Target:", len(apps) * TARGET_PER_APP)
    print("Apps:", len(apps))
    print("Output:", OUTPUT_DIR)

    for app in apps:
        name = app["app_name"]
        app_id = int(app["app_id"])
        category = app["category"]

        count = collect_app(name, app_id, category)
        total += count
        category_totals[category] += count

        if count != TARGET_PER_APP:
            incomplete.append((name, count))

    print("\n========== COLLECTION SUMMARY ==========")
    print("Total reviews:", total)
    print("Apps processed:", len(apps))

    print("\nReviews by category:")
    for category, count in sorted(category_totals.items()):
        print(f"{category}: {count}")

    print("\nRaw data folder:", OUTPUT_DIR)

    if total == 6000 and not incomplete:
        print("\nSUCCESS: 6000 reviews collected")
    else:
        print("\nWARNING: Collection incomplete")
        for name, count in incomplete:
            print(f"{name}: {count}/{TARGET_PER_APP}")


if __name__ == "__main__":
    main()

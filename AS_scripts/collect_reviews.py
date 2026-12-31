import argparse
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


def collect_app(app_name, app_id, category, max_pages):
    reviews = []
    seen_ids = set()
    pages_collected = 0
    errors = []
    empty_pages = []

    print(f"\n=== {app_name} ({category}) ===")

    for page in range(1, max_pages + 1):
        if len(reviews) >= TARGET_PER_APP:
            break

        try:
            entries = fetch_page(app_id, page)
        except (requests.RequestException, ValueError, KeyError, TypeError) as error:
            message = f"Page {page} failed: {error}"
            errors.append(message)
            print(message)
            break


        if not entries:
            empty_pages.append(page)
            print(f"Page {page}: no reviews returned, trying next page")
            continue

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

        if len(reviews) < TARGET_PER_APP and page < max_pages:
            time.sleep(DELAY_SECONDS)

    if not reviews:
        status = "failed" if errors or empty_pages else "completed"
    elif errors or empty_pages:
        status = "partial"
    else:
        status = "completed"

    result = {
        "app_name": app_name,
        "app_id": app_id,
        "category": category,
        "country": "us",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "pages_collected": pages_collected,
        "total_reviews": len(reviews),
        "status": status,
        "empty_pages": empty_pages,
        "errors": errors,
        "reviews": reviews,
    }

    output_file = OUTPUT_DIR / f"{app_name}_raw.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)

    print(f"Saved: {output_file} (status: {status})")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apps",
        nargs="+",
        help="App names or IDs, separated by spaces (quote names with spaces)",
    )
    parser.add_argument(
        "--max-pages", type=int, default=MAX_PAGES,
        help=f"Maximum RSS pages per app (default: {MAX_PAGES})",
    )
    args = parser.parse_args()

    if args.max_pages < 1:
        parser.error("--max-pages must be at least 1")

    if not CATALOG.exists():
        raise FileNotFoundError("Run collection_plan.py first.")

    with open(CATALOG, newline="", encoding="utf-8") as file:
        catalog = list(csv.DictReader(file))

    if args.apps:
        requested = {value.casefold() for value in args.apps}
        apps = [
            app for app in catalog
            if app["app_name"].casefold() in requested
            or app["app_id"] in requested
        ]
        matched = {
            value.casefold()
            for app in apps
            for value in (app["app_name"], app["app_id"])
        }
        unknown = requested - matched
        if unknown:
            parser.error(f"Unknown app(s): {', '.join(sorted(unknown))}")
    else:
        apps = catalog

    OUTPUT_DIR.mkdir(parents=True, exist_ok=False)

    total = 0
    category_totals = Counter()
    status_totals = Counter()
    errors = []
    started = time.monotonic()

    print("=== Apple App Store Collection ===")
    print("Target:", len(apps) * TARGET_PER_APP)
    print("Apps:", len(apps))
    print("Max pages per app:", args.max_pages)
    print("Run ID:", RUN_ID)
    print("Output:", OUTPUT_DIR)

    for app in apps:
        result = collect_app(app["app_name"], int(app["app_id"]), app["category"], args.max_pages)
        total += result["total_reviews"]
        category_totals[app["category"]] += result["total_reviews"]
        status_totals[result["status"]] += 1
        errors.extend(f'{app["app_name"]}: {error}' for error in result["errors"])

    overall_status = (
        "failed" if status_totals["failed"] == len(apps)
        else "partial" if status_totals["failed"] or status_totals["partial"]
        else "completed"
    )
    duration = round(time.monotonic() - started, 2)
    summary = {
        "run_id": RUN_ID,
        "status": overall_status,
        "apps_processed": len(apps),
        "reviews_retrieved": total,
        "max_pages": args.max_pages,
        "app_status_counts": dict(status_totals),
        "duration_seconds": duration,
        "errors": errors,
    }
    with open(OUTPUT_DIR / "collection_summary.json", "w", encoding="utf-8") as file:
        json.dump(summary, file, ensure_ascii=False, indent=2)

    print("\n========== COLLECTION SUMMARY ==========")
    print("Total reviews:", total)
    print("Apps processed:", len(apps))
    print("Overall status:", overall_status)
    print("Duration (seconds):", duration)
    print("\nReviews by category:")
    for category, count in sorted(category_totals.items()):
        print(f"{category}: {count}")
    print("\nRaw data folder:", OUTPUT_DIR)
    print("Summary:", OUTPUT_DIR / "collection_summary.json")
    for error in errors:
        print("ERROR:", error)


if __name__ == "__main__":
    main()

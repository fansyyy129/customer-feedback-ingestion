
import csv
import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import argparse  # edited on 12/19

from langdetect import detect, DetectorFactory

DetectorFactory.seed = 0

RAW_ROOT = Path("data/raw")
OUTPUT_FILE = Path("data/reviews_cleaned.csv")

FIELDS = [
    "app_id",
    "review_id",
    "first_run_id",
    "rating",
    "review_title",
    "review_text",
    "review_date",
    "app_version",
    "language",
]


def get_label(review, field):
    value = review.get(field)
    return value.get("label") if isinstance(value, dict) else None


def clean_text(value):
    if value is None:
        return None

    text = unicodedata.normalize("NFC", str(value))
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.strip()

    return text if text else None


def parse_timestamp(value):
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            return None

        return parsed.astimezone(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    except (ValueError, TypeError):
        return None


def parse_rating(value):
    try:
        rating = int(value)
        return rating if 1 <= rating <= 5 else None
    except (TypeError, ValueError):
        return None


def detect_language(text):
    if not text or len(text) < 10:
        return "unknown"

    try:
        return detect(text)
    except Exception:
        return "unknown"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=str, default=None)
    args = parser.parse_args()
    
    if not RAW_ROOT.exists():
        raise FileNotFoundError("Raw data folder not found.")

    batches = sorted(path for path in RAW_ROOT.iterdir() if path.is_dir())

    if not batches:
        raise FileNotFoundError("No collection batches found.")

    batch_dir = RAW_ROOT / args.batch if args.batch else batches[-1]

    if not batch_dir.is_dir():
        raise FileNotFoundError(f"Batch not found: {batch_dir}")

    run_id = batch_dir.name

    records = []
    seen_ids = set()
    stats = Counter()

    print("=== APPLE STORE DATA PREPROCESSING ===")
    print("Source batch:", batch_dir)

    for filepath in sorted(batch_dir.glob("*_raw.json")):
        with open(filepath, encoding="utf-8") as file:
            data = json.load(file)

        app_id = data.get("app_id")
        app_name = data.get("app_name")

        print("Processing:", app_name)

        for review in data.get("reviews", []):
            stats["raw_reviews"] += 1
            
            review_id = clean_text(get_label(review, "id"))
            
            if not review_id or app_id is None:
                stats["missing_keys"] += 1
                continue
            
            key = (app_id, review_id)
            
            if key in seen_ids:
                stats["duplicate_ids"] += 1
                continue
            
            seen_ids.add(key)
            
            rating = parse_rating(get_label(review, "im:rating"))

            review_date = parse_timestamp(get_label(review, "updated"))

            if rating is None:
                stats["invalid_ratings"] += 1
                continue

            if review_date is None:
                stats["invalid_dates"] += 1
                continue

            title = clean_text(get_label(review, "title"))

            text = clean_text(get_label(review, "content"))

            if text is None:
                stats["missing_text"] += 1
                continue

            version = clean_text(get_label(review, "im:version"))

            if version is None:
                stats["missing_versions"] += 1

            records.append({
                "app_id": app_id,
                "review_id": review_id,
                "first_run_id": run_id,
                "rating": rating,
                "review_title": title,
                "review_text": text,
                "review_date": review_date,
                "app_version": version,
                "language": detect_language(text),
            })

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS,
        )
        writer.writeheader()
        writer.writerows(records)

    print("\n========== PREPROCESSING SUMMARY ==========")
    print("Raw reviews:", stats["raw_reviews"])
    print("Processed reviews:", len(records))
    print("Missing keys:", stats["missing_keys"])
    print("Duplicate IDs skipped:", stats["duplicate_ids"])
    print("Invalid ratings skipped:", stats["invalid_ratings"])
    print("Invalid dates skipped:", stats["invalid_dates"])
    print("Missing text skipped:", stats["missing_text"])
    print("Missing versions retained:", stats["missing_versions"])
    print("Output:", OUTPUT_FILE)

    if len(records) == 6000:
        print("\nSUCCESS: 6000 reviews processed")
    else:
        print("\nNOTE: Review count changed during preprocessing")


if __name__ == "__main__":
    main()


import argparse
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import mysql.connector


RAW_ROOT = Path("data/raw")
CATALOG_FILE = Path("data/app_catalog.csv")
CLEANED_FILE = Path("data/reviews_cleaned.csv")


def get_connection():
    # Read MySQL credentials from environment variables
    return mysql.connector.connect(
        host="localhost",
        port=3306,
        user=os.getenv("MYSQL_USER", "root"),
        password=os.environ["MYSQL_PASSWORD"],
        database="apple_reviews_db",
    )


def load_apps(cursor):
    # Insert app metadata; keep existing records unchanged
    with open(CATALOG_FILE, newline="", encoding="utf-8") as file:
        apps = list(csv.DictReader(file))

    sql = """
        INSERT IGNORE INTO apps
        (app_id, app_name, category, store_country)
        VALUES (%s, %s, %s, %s)
    """

    for app in apps:
        cursor.execute(sql, (
            int(app["app_id"]),
            app["app_name"],
            app["category"],
            "US",
        ))

    print("Apps checked:", len(apps))


def load_collection_run(cursor, batch_id):
    # Read collection timestamps from the original batch
    batch_dir = RAW_ROOT / batch_id

    if not batch_dir.is_dir():
        raise FileNotFoundError(f"Batch not found: {batch_dir}")

    timestamps = []

    for filepath in sorted(batch_dir.glob("*_raw.json")):
        with open(filepath, encoding="utf-8") as file:
            data = json.load(file)

        collected_at = data.get("collected_at")

        if collected_at:
            dt = datetime.fromisoformat(
                collected_at.replace("Z", "+00:00")
            )
            timestamps.append(
                dt.astimezone(timezone.utc).replace(tzinfo=None)
            )

    if not timestamps:
        raise ValueError("No collection timestamps found.")

    sql = """
        INSERT IGNORE INTO collection_runs
        (run_id, source, store_country,
         started_at, completed_at, status)
        VALUES (%s, %s, %s, %s, %s, %s)
    """

    cursor.execute(sql, (
        batch_id,
        "Apple App Store RSS",
        "US",
        min(timestamps),
        max(timestamps),
        "completed",
    ))

    print("Collection run:", batch_id)


def load_reviews(cursor, batch_id):
    # Read the cleaned CSV produced by preprocessing
    with open(CLEANED_FILE, newline="", encoding="utf-8") as file:
        reviews = list(csv.DictReader(file))

    # Prevent accidentally importing a different batch
    if any(row["first_run_id"] != batch_id for row in reviews):
        raise ValueError(
            "CSV batch does not match the selected batch. "
            "Run preprocessing for this batch first."
        )

    sql = """
        INSERT IGNORE INTO reviews
        (app_id, review_id, first_run_id, rating,
         review_title, review_text, review_date,
         app_version, language)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    inserted = 0

    for review in reviews:
        cursor.execute(sql, (
            int(review["app_id"]),
            review["review_id"],
            batch_id,
            int(review["rating"]),
            review["review_title"] or None,
            review["review_text"],
            review["review_date"],
            review["app_version"] or None,
            review["language"] or None,
        ))

        inserted += cursor.rowcount

    print("Reviews processed:", len(reviews))
    print("New reviews inserted:", inserted)
    print("Existing reviews skipped:", len(reviews) - inserted)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", required=True)
    args = parser.parse_args()

    connection = get_connection()
    cursor = connection.cursor()

    try:
        load_apps(cursor)
        load_collection_run(cursor, args.batch)
        load_reviews(cursor, args.batch)

        connection.commit()
        print("\nSUCCESS: Database ingestion completed")

    except Exception:
        connection.rollback()
        print("\nERROR: Database changes rolled back")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()

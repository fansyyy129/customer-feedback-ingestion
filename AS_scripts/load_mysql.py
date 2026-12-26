import argparse
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import mysql.connector
from mysql.connector import errorcode

RAW_ROOT = Path("data/raw")
CATALOG_FILE = Path("data/app_catalog.csv")
CLEANED_FILE = Path("data/reviews_cleaned.csv")


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        port=3306,
        user=os.getenv("MYSQL_USER", "root"),
        password=os.environ["MYSQL_PASSWORD"],
        database="apple_reviews_db",
    )


def load_apps(cursor):
    with open(CATALOG_FILE, newline="", encoding="utf-8") as file:
        apps = list(csv.DictReader(file))

    sql = """
        INSERT INTO apps (app_id, app_name, category, store_country)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE app_id = app_id
    """
    for app in apps:
        cursor.execute(sql, (
            int(app["app_id"]), app["app_name"], app["category"], "US"
        ))
    print("Apps checked:", len(apps))


def get_collection_metadata(batch_id):
    batch_dir = RAW_ROOT / batch_id
    if not batch_dir.is_dir():
        raise FileNotFoundError(f"Batch not found: {batch_dir}")

    timestamps = []
    for filepath in sorted(batch_dir.glob("*_raw.json")):
        with open(filepath, encoding="utf-8") as file:
            data = json.load(file)
        if data.get("collected_at"):
            dt = datetime.fromisoformat(data["collected_at"].replace("Z", "+00:00"))
            if dt.tzinfo is None:
                raise ValueError(f"Timezone missing in {filepath}")
            timestamps.append(dt.astimezone(timezone.utc).replace(tzinfo=None))

    if not timestamps:
        raise ValueError("No collection timestamps found.")

    summary_file = batch_dir / "collection_summary.json"
    if summary_file.exists():
        with open(summary_file, encoding="utf-8") as file:
            summary = json.load(file)
        if summary.get("run_id") != batch_id:
            raise ValueError("Collection summary run_id does not match --batch")
        status = summary.get("status")
        if status not in {"completed", "partial", "failed"}:
            raise ValueError(f"Invalid collection status: {status!r}")
        print("Collection status (from summary):", status)
    else:
        # Legacy batches did not produce collection_summary.json.
        # Their collection status cannot be verified from a summary.
        status = "unknown"
        print("Collection status: unknown (legacy batch without summary)")

    return min(timestamps), max(timestamps), status


def load_collection_run(cursor, batch_id):
    started_at, completed_at, status = get_collection_metadata(batch_id)
    sql = """
        INSERT INTO collection_runs
        (run_id, source, store_country, started_at, completed_at, status)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE run_id = run_id
    """
    cursor.execute(sql, (
        batch_id, "Apple App Store RSS", "US", started_at, completed_at, status
    ))
    # Existing run metadata is deliberately not overwritten on reimport.
    print("Collection run:", batch_id)


def load_reviews(cursor, batch_id):
    with open(CLEANED_FILE, newline="", encoding="utf-8") as file:
        reviews = list(csv.DictReader(file))

    if any(row["first_run_id"] != batch_id for row in reviews):
        raise ValueError(
            "CSV batch does not match the selected batch. "
            "Run preprocessing for this batch first."
        )

    sql = """
        INSERT INTO reviews
        (app_id, review_id, first_run_id, rating, review_title,
         review_text, review_date, app_version, language)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    inserted = 0
    duplicates = 0
    for review in reviews:
        try:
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
            inserted += 1
        except mysql.connector.IntegrityError as error:
            # Only a duplicate PRIMARY KEY on reviews is considered an existing review.
            # Other constraint errors must not be silently skipped.
            if error.errno == errorcode.ER_DUP_ENTRY and "PRIMARY" in (error.msg or ""):
                duplicates += 1
            else:
                raise

    print("Reviews processed:", len(reviews))
    print("New reviews inserted:", inserted)
    print("Existing reviews skipped (duplicate IDs):", duplicates)
    print("Database load failures: 0")
    return {"processed": len(reviews), "inserted": inserted, "duplicates": duplicates, "failed": 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", required=True)
    args = parser.parse_args()

    # Validate collection metadata and cleaned input before making DB changes.
    # For legacy batches, status is 'unknown' rather than falsely 'completed'.
    get_collection_metadata(args.batch)
    if not CLEANED_FILE.is_file():
        raise FileNotFoundError(f"Preprocessed CSV not found: {CLEANED_FILE}")

    connection = get_connection()
    cursor = connection.cursor()
    try:
        load_apps(cursor)
        load_collection_run(cursor, args.batch)
        load_reviews(cursor, args.batch)
        connection.commit()
        print("\nSUCCESS: Database ingestion completed")
    except Exception as error:
        connection.rollback()
        print(f"\nERROR: Database ingestion failed; transaction rolled back: {error}")
        raise
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()

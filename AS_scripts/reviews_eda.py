
import json
import re
from pathlib import Path

import pandas as pd
from langdetect import detect, DetectorFactory

DetectorFactory.seed = 0

RAW_ROOT = Path("data/raw")


def get_label(review, field):
    value = review.get(field, {})
    return value.get("label") if isinstance(value, dict) else None


def detect_language(text):
    if not isinstance(text, str) or len(text.strip()) < 10:
        return "unknown"
    try:
        return detect(text)
    except Exception:
        return "unknown"


def classify_feedback(text):
    if not isinstance(text, str) or not text.strip():
        return "empty"

    normalized = text.lower().strip(" .!?")
    words = re.findall(r"\b\w+\b", normalized)

    generic = {
        "good", "great", "nice", "love it",
        "awesome", "excellent", "bad",
        "terrible", "amazing", "perfect",
        "best app", "worst app", "ok", "okay",
    }

    if normalized in generic:
        return "generic"

    indicators = [
        "because", "when", "after", "before",
        "problem", "issue", "bug", "crash",
        "update", "feature", "payment",
        "subscription", "customer service",
        "delivery", "refund", "order",
        "wish", "suggest", "please add",
        "doesn't work", "not working",
        "i use", "i tried", "i can't",
        "i would like",
    ]

    if any(term in normalized for term in indicators):
        return "potentially_meaningful"

    if len(words) >= 15:
        return "potentially_meaningful"

    return "uncertain"


def main():
    batches = sorted(
        path for path in RAW_ROOT.iterdir()
        if path.is_dir()
    ) if RAW_ROOT.exists() else []

    if not batches:
        raise FileNotFoundError(
            "No raw data found. Run collect_reviews.py first."
        )

    batch_dir = batches[-1]
    records = []

    for filepath in sorted(batch_dir.glob("*_raw.json")):
        with open(filepath, encoding="utf-8") as file:
            data = json.load(file)

        for review in data.get("reviews", []):
            records.append({
                "app_name": data.get("app_name"),
                "app_id": data.get("app_id"),
                "category": data.get("category"),
                "review_id": get_label(review, "id"),
                "rating_raw": get_label(review, "im:rating"),
                "review_title": get_label(review, "title"),
                "review_text": get_label(review, "content"),
                "review_date_raw": get_label(review, "updated"),
                "app_version": get_label(review, "im:version"),
            })

    if not records:
        raise ValueError("No reviews found in latest batch.")

    df = pd.DataFrame(records)

    for col in ["review_id", "rating_raw", "review_title", "review_text", "review_date_raw", "app_version"]:
        df[col] = df[col].replace(r"^\s*$", pd.NA, regex=True)

    df["rating"] = pd.to_numeric(df["rating_raw"], errors="coerce")
    df["review_date"] = pd.to_datetime(df["review_date_raw"], errors="coerce", utc=True)
    df["words"] = df["review_text"].fillna("").apply(lambda x: len(re.findall(r"\b\w+\b", x)))
    df["characters"] = df["review_text"].fillna("").str.len()
    df["language"] = df["review_text"].apply(detect_language)
    df["feedback_class"] = df["review_text"].apply(classify_feedback)

    print("\n[1] DATASET OVERVIEW")
    print("Total reviews:", len(df))
    print("Apps:", df["app_name"].nunique())
    print("Categories:", df["category"].nunique())
    print("\nReviews by app:")
    print(df["app_name"].value_counts().sort_index().to_string())
    print("\nReviews by category:")
    print(df["category"].value_counts().sort_index().to_string())

    print("\n[2] DATA COMPLETENESS")
    fields = ["review_id", "rating", "review_title","review_text", "review_date", "app_version"]
    missing = pd.DataFrame({
        "missing": df[fields].isna().sum(),
        "missing_pct": (df[fields].isna().mean() * 100).round(2),})
    print(missing.to_string())

    print("\n[3] CONSISTENCY & DUPLICATES")
    print("Duplicate review IDs:",
          df.duplicated(["app_id", "review_id"]).sum())
    print("Duplicate review texts:",
          df.duplicated(["app_id", "review_text"]).sum())
    print("Invalid ratings:",
          (df["rating"].notna() & ~df["rating"].isin([1, 2, 3, 4, 5])).sum())
    print("Invalid dates:",
          (df["review_date_raw"].notna() & df["review_date"].isna()).sum())

    print("\n[4] TIMESTAMP COVERAGE")
    print("Earliest:", df["review_date"].min())
    print("Latest:", df["review_date"].max())
    print(df.groupby("app_name")["review_date"].agg(["min", "max"]).to_string())

    print("\n[5] RATING DISTRIBUTION")
    ratings = df["rating"].value_counts().sort_index()
    for rating, count in ratings.items():
        print(f"{rating:g} stars: {count} "
              f"({count / len(df) * 100:.2f}%)")
    print("Average rating:", round(df["rating"].mean(), 2))

    print("\n[6] REVIEW LENGTH")
    print("Average words:", round(df["words"].mean(), 2))
    print("Median words:", df["words"].median())
    print("Average characters:", round(df["characters"].mean(), 2))
    print("Under 10 words:", f"{(df['words'] < 10).mean() * 100:.2f}%")

    print("\n[7] LANGUAGE DISTRIBUTION")
    languages = df["language"].value_counts()
    for language, count in languages.items():
        print(f"{language}: {count} "
              f"({count / len(df) * 100:.2f}%)")

    print("\n[8] FEEDBACK CLASSIFICATION (HEURISTIC)")
    feedback = df["feedback_class"].value_counts()
    for label, count in feedback.items():
        print(f"{label}: {count} "
              f"({count / len(df) * 100:.2f}%)")

    print("\n[9] APP-LEVEL SUMMARY")
    app_summary = df.groupby(["app_name", "category"]).agg(
        reviews=("review_id", "size"),
        avg_rating=("rating", "mean"),
        avg_words=("words", "mean"),
        missing_versions=("app_version", lambda x: x.isna().sum()),
    ).round(2)
    print(app_summary.to_string())

    print("\n[10] CATEGORY-LEVEL SUMMARY")
    category_summary = df.groupby("category").agg(
        reviews=("review_id", "size"),
        avg_rating=("rating", "mean"),
        avg_words=("words", "mean"),
    ).round(2)
    print(category_summary.to_string())


if __name__ == "__main__":
    main()

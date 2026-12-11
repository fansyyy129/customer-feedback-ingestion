
import csv
from pathlib import Path

APPS = [
    ("Spotify", 324684580, "Music"),
    ("SoundCloud", 336353151, "Music"),
    ("Shazam", 284993459, "Music"),

    ("Amazon_Shopping", 297606951, "Shopping"),
    ("eBay", 282614216, "Shopping"),
    ("Etsy", 477128284, "Shopping"),

    ("Notion", 1232780281, "Productivity"),
    ("Todoist", 572688855, "Productivity"),
    ("Evernote", 281796108, "Productivity"),

    ("Airbnb", 401626263, "Travel"),
    ("Booking", 367003839, "Travel"),
    ("Tripadvisor", 284876795, "Travel"),

    ("DoorDash", 719972451, "Food Delivery"),
    ("Uber_Eats", 1058959277, "Food Delivery"),
    ("Grubhub", 302920553, "Food Delivery"),
]

OUTPUT = Path("data/app_catalog.csv")


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["app_name", "app_id", "category"])
        writer.writerows(APPS)

    print("=== Collection Plan ===")
    print("Apps:", len(APPS))
    print("Categories:", len(set(row[2] for row in APPS)))
    print("Target per app: 400")
    print("Total target:", len(APPS) * 400)
    print("Saved:", OUTPUT)


if __name__ == "__main__":
    main()

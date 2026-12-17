"""
Add real enrollment numbers to the Udemy course catalog.

The catalog (processed/courses_processed.csv) comes from the public Kaggle
"Udemy Courses" dataset (3,678 courses, snapshot from 2017). That dataset has
no star ratings and no instructor names, so the app shows only what it does
contain: students, reviews and lectures.

Usage:
    python scripts/enrich_udemy_stats.py --source path/to/udemy_courses.csv

The source must have: course_id, num_subscribers, num_reviews, num_lectures.
"""
import argparse

import pandas as pd

CATALOG = "processed/courses_processed.csv"


def main(source: str):
    src = pd.read_csv(source, usecols=["course_id", "num_subscribers", "num_reviews", "num_lectures"])
    # Duplicate ids exist in the dataset; keep the row with the most complete numbers
    src = (src.assign(_nulls=src.isna().sum(axis=1))
              .sort_values("_nulls").drop_duplicates("course_id").drop(columns="_nulls"))

    cat = pd.read_csv(CATALOG)
    cat = cat.drop(columns=[c for c in ("rating", "students", "reviews", "lectures") if c in cat.columns])
    cat["instructor"] = ""   # not in the dataset — never invent one
    out = cat.merge(src, left_on="courseId", right_on="course_id", how="left").drop(columns="course_id")
    out = out.rename(columns={"num_subscribers": "students", "num_reviews": "reviews", "num_lectures": "lectures"})
    for col in ("students", "reviews", "lectures"):
        out[col] = out[col].astype("Int64")

    missing = out["students"].isna().sum()
    out.to_csv(CATALOG, index=False)
    print(f"✅ {len(out)} courses · {len(out) - missing} with enrollment numbers · {missing} unknown")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", required=True)
    main(p.parse_args().source)

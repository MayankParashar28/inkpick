"""
Verify the YouTube courses against YouTube itself.

For every URL in processed/youtube_courses.csv this asks YouTube's public
oEmbed endpoint (no API key) for the video's real title and channel:
  - videos that don't exist are removed
  - titles and channel names are replaced with YouTube's own
YouTube has no star ratings, so none are stored.

Usage:
    python scripts/verify_youtube_courses.py
"""
import httpx
import pandas as pd

PATH = "processed/youtube_courses.csv"
OEMBED = "https://www.youtube.com/oembed"


def main():
    df = pd.read_csv(PATH)
    keep = []
    with httpx.Client(timeout=15) as client:
        for row in df.to_dict("records"):
            r = client.get(OEMBED, params={"url": row["url"], "format": "json"})
            if r.status_code != 200:
                print(f"❌ removed (HTTP {r.status_code}): {row['url']}")
                continue
            info = r.json()
            row["title"], row["instructor"] = info["title"], info["author_name"]
            keep.append(row)
            print(f"✅ {info['title']} — {info['author_name']}")
    cols = ["courseId", "title", "instructor", "platform", "category", "url"]
    pd.DataFrame(keep)[cols].to_csv(PATH, index=False)
    print(f"{len(keep)} of {len(df)} videos verified")


if __name__ == "__main__":
    main()

"""Copy opening hours and reviews from the Google Business Profile into _data/.

Run daily by .github/workflows/sync-google.yml. Needs GOOGLE_PLACES_KEY and PLACE_ID.
Writes _data/hours.yml and _data/reviews.json. Each file is left alone if Google
returns nothing for it. Test without the API: python3 sync_google.py saved-response.json
"""
import json
import os
import sys
import urllib.request

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
ORDER = DAYS[1:] + DAYS[:1]  # show Monday first
MIN_STARS = 4  # only show 4 and 5 star reviews on the site

if len(sys.argv) > 1:
    with open(sys.argv[1]) as f:
        data = json.load(f)
else:
    req = urllib.request.Request(
        f"https://places.googleapis.com/v1/places/{os.environ['PLACE_ID']}",
        headers={
            "X-Goog-Api-Key": os.environ["GOOGLE_PLACES_KEY"],
            "X-Goog-FieldMask": "regularOpeningHours,rating,userRatingCount,reviews,googleMapsUri",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)

# Reviews: Google returns up to 5, its "most relevant" first.
reviews = []
for rv in data.get("reviews", []):
    text = (rv.get("originalText") or rv.get("text") or {}).get("text", "").strip()
    if rv.get("rating", 0) < MIN_STARS or not text:
        continue
    author = rv.get("authorAttribution", {})
    reviews.append({
        "name": author.get("displayName", "Google user"),
        "author_url": author.get("uri", ""),
        "rating": rv["rating"],
        "text": text,
        "date": rv.get("publishTime", "")[:10],
        "url": rv.get("googleMapsUri", ""),
    })
if reviews:
    with open("_data/reviews.json", "w") as f:
        json.dump({
            "rating": data.get("rating"),
            "count": data.get("userRatingCount"),
            "maps_url": data.get("googleMapsUri", ""),
            "reviews": reviews,
        }, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"Reviews: {len(reviews)} written, rating {data.get('rating')} from {data.get('userRatingCount')}")
else:
    print("Google returned no usable reviews, _data/reviews.json left unchanged.")

# Opening hours
periods = data.get("regularOpeningHours", {}).get("periods")
if not periods:
    sys.exit("Google returned no opening hours, _data/hours.yml left unchanged.")

hhmm = lambda t: f"{t.get('hour', 0):02d}:{t.get('minute', 0):02d}"
by_day = {d: [] for d in DAYS}
for p in periods:
    if "close" not in p:
        sys.exit("Google says open 24 hours, which this script does not handle. _data/hours.yml left unchanged.")
    by_day[DAYS[p["open"]["day"]]].append((hhmm(p["open"]), hhmm(p["close"])))

lines = [
    "# Copied from Google Business Profile every day by .github/workflows/sync-google.yml.",
    "# Change the hours in Google, not here: this file is overwritten.",
    "days:",
]
for d in ORDER:
    lines.append(f"  - name: {d}")
    if by_day[d]:
        lines.append("    periods:")
        for o, c in sorted(by_day[d]):
            lines.append(f'      - opens: "{o}"')
            lines.append(f'        closes: "{c}"')
    else:
        lines.append("    closed: true")

with open("_data/hours.yml", "w") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))

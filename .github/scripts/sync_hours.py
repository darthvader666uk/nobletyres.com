"""Copy the opening hours from the Google Business Profile into _data/hours.yml.

Run daily by .github/workflows/sync-hours.yml. Needs GOOGLE_PLACES_KEY and PLACE_ID.
Stops with an error (and leaves the file alone) if Google returns no hours.
"""
import json
import os
import sys
import urllib.request

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
ORDER = DAYS[1:] + DAYS[:1]  # show Monday first
OUT = "_data/hours.yml"

req = urllib.request.Request(
    f"https://places.googleapis.com/v1/places/{os.environ['PLACE_ID']}",
    headers={"X-Goog-Api-Key": os.environ["GOOGLE_PLACES_KEY"], "X-Goog-FieldMask": "regularOpeningHours"},
)
with urllib.request.urlopen(req, timeout=30) as r:
    data = json.load(r)

periods = data.get("regularOpeningHours", {}).get("periods")
if not periods:
    sys.exit(f"Google returned no opening hours, file left unchanged: {data}")

hhmm = lambda t: f"{t.get('hour', 0):02d}:{t.get('minute', 0):02d}"
by_day = {d: [] for d in DAYS}
for p in periods:
    if "close" not in p:
        sys.exit("Google says open 24 hours, which this script does not handle. File left unchanged.")
    by_day[DAYS[p["open"]["day"]]].append((hhmm(p["open"]), hhmm(p["close"])))

lines = [
    "# Copied from Google Business Profile every day by .github/workflows/sync-hours.yml.",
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

with open(OUT, "w") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))

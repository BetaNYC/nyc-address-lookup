"""data/out.csv -> data/out_ll.csv, with Geosupport's corner answers (x/y in NY State Plane feet,
EPSG:2263) turned into lon/lat, for tests/referee.ts:  uv run --with pyproj python tests/to_lonlat.py"""
import csv
from pyproj import Transformer

t = Transformer.from_crs("EPSG:2263", "EPSG:4326", always_xy=True)
r = csv.DictReader(open("data/out.csv"))
w = csv.DictWriter(open("data/out_ll.csv", "w", newline=""), r.fieldnames)
w.writeheader()
for o in r:
    if not o["lat"] and o["x"]:
        o["lon"], o["lat"] = (round(v, 6) for v in t.transform(float(o["x"]), float(o["y"])))
    w.writerow(o)

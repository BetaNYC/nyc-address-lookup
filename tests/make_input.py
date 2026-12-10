"""Turn the files from fetch.sh into data/in.csv (what batch.py reads) and data/points.csv
(each record's own map point and, for 311, the City's own lot, used by score.py).

  python tests/make_input.py [--slam PATH]

--slam PATH: a BetaNYC/SLAM checkout. Adds its PAD matcher's cleanup readings for the liquor
licenses (house-number ranges, Queens numbers with spaces, unit text, ...) as "parts" rows."""
import csv, re, sys
from fixes import readings  # place aliases and number cleanup
COUNTY = {"NEW YORK": "1", "BRONX": "2", "KINGS": "3", "QUEENS": "4", "RICHMOND": "5"}
BORO = {"MANHATTAN": "1", "BRONX": "2", "BROOKLYN": "3", "QUEENS": "4", "STATEN ISLAND": "5"}
cands = None
if "--slam" in sys.argv:
    sys.path.insert(0, sys.argv[sys.argv.index("--slam") + 1] + "/pipeline")
    from slam_pipeline.padmatch import candidates as cands
rows, pts = [], []
def add(src, kind, rid, boro, z, a, b="", c=""):
    rows.append([src, kind, rid, boro, (z or "")[:5], a, b, c])
for r in csv.DictReader(open("data/sla.csv")):
    rid, b = "sla:" + r["licensepermitid"], COUNTY.get(r["premisescounty"].upper(), "")
    m = re.search(r"POINT \(([-\d.]+) ([-\d.]+)\)", r["georeference"] or "")
    pts.append([rid, b, m[1] if m else "", m[2] if m else "", ""])
    t = r["actualaddressofpremises"]
    add("liquor license", "address", rid, b, r["zipcode"], t)
    if cands and b:
        for num, street, rule in cands(t, b):
            add("liquor license", "parts", rid, b, r["zipcode"], num, street, rule)
    for num, street, rule in readings(t, b) if b else []:
        add("liquor license", "parts", rid, b, r["zipcode"], num, street, rule)
    if m2 := re.match(r"^\s*(?:CORNER OF\s+)?(.+?)\s+(?:AND|&|/)\s+(.+?)\s*$", t, re.I):
        add("liquor license", "corner", rid, b, r["zipcode"], m2[1], m2[2])
for t, kind in (("ADDRESS", "address"), ("PLACENAME", "address"), ("INTERSECTION", "corner"), ("BLOCKFACE", "block")):
    for r in csv.DictReader(open(f"data/311_{t}.csv")):
        rid, b = "311:" + r["unique_key"], BORO.get(r["borough"].upper(), "")
        pts.append([rid, b, r["longitude"], r["latitude"], r["bbl"]])
        a = {"address": [r["incident_address"]], "corner": [r["intersection_street_1"], r["intersection_street_2"]],
             "block": [r["street_name"], r["cross_street_1"], r["cross_street_2"]]}[kind]
        add("311 " + {"PLACENAME": "place name"}.get(t, kind), kind, rid, b, r["incident_zip"], *a)
for r in csv.DictReader(open("data/crashes.csv")):
    rid, b = "nypd:" + r["collision_id"], BORO.get(r["borough"].upper(), "")
    on, cross, off = (r[k].strip() for k in ("on_street_name", "cross_street_name", "off_street_name"))
    if on and cross: add("NYPD crash corner", "corner", rid, b, r["zip_code"], on, cross)
    elif off: add("NYPD crash address", "address", rid, b, r["zip_code"], off)
    else: continue  # one street name only: nothing to look up
    pts.append([rid, b, r["longitude"], r["latitude"], ""])
csv.writer(open("data/in.csv", "w", newline="")).writerows([["source", "kind", "id", "boro", "zip", "a", "b", "c"], *rows])
csv.writer(open("data/points.csv", "w", newline="")).writerows([["id", "boro", "lon", "lat", "city_bbl"], *pts])
print(len(rows), "lookups,", len(pts), "records")

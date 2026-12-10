"""Score data/out.csv (from batch.py) by source and borough. Needs pyproj:

  uv run --with pyproj python tests/score.py

Per record, the first answer wins in this order: the address as written, then cleaned
readings ("parts"), then a street corner. Safety rules, as in SLAM's PAD matcher: a cleaned
reading that could land on the wrong building (a range, a cut-off word, ...) must fall within
1,000 ft of the record's own point; a corner of two streets that cross twice takes the
crossing nearest the record's own point, within 500 ft, and is left unplaced without a point."""
import csv, math
from pyproj import Transformer

SAFE = ("as written",)  # cleaned readings that cannot move to another building
grid = Transformer.from_crs("EPSG:2263", "EPSG:4326", always_xy=True)  # NY State Plane (ft)
B = {"1": "Manhattan", "2": "Bronx", "3": "Brooklyn", "4": "Queens", "5": "Staten Island", "": "no borough"}


def feet(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])) * 364000, (a[1] - b[1]) * 364000)


pts = {r["id"]: r for r in csv.DictReader(open("data/points.csv"))}
src = {r["id"]: r["source"] for r in csv.DictReader(open("data/in.csv")) if r["kind"] != "parts"}
ans = {}
for o in csv.DictReader(open("data/out.csv")):
    if o["ok"] != "1":
        continue
    p = pts[o["id"]]
    own = (float(p["lon"]), float(p["lat"])) if p["lon"] and abs(float(p["lat"] or 0)) > 1 else None
    at = ((float(o["lon"]), float(o["lat"])) if o["lon"] else grid.transform(float(o["x"]), float(o["y"])) if o["x"] else None)
    d = feet(at, own) if at and own else None
    if o["kind"] == "parts" and o["note"] not in SAFE and own and (d is None or d > 1000):
        continue
    if o["note"].startswith("similar") and not own:
        continue  # a similar-sounding street with no point to check: too risky
    if o["note"].startswith("compass"):
        if d is None or d > 500:
            continue
        prev = ans.get(o["id"])
        if prev and prev["kind"] == "corner" and prev["note"].startswith("compass") and prev["d"] is not None and prev["d"] <= d:
            continue
        if prev and prev["kind"] != "corner":
            continue
    elif o["id"] in ans and not ans[o["id"]]["note"].startswith("compass"):
        continue  # keep the first answer
    ans[o["id"]] = {**o, "d": d}

S = {}
for rid, source in src.items():
    a = ans.get(rid)
    for k in ((source, B[pts[rid]["boro"]]), (source, "All")):
        c = S.setdefault(k, {"n": 0, "found": 0, "city": 0, "same": 0, "d": []})
        c["n"] += 1
        if a:
            c["found"] += 1
            if pts[rid]["city_bbl"] and a["bbl"]:
                c["city"] += 1; c["same"] += a["bbl"] == pts[rid]["city_bbl"]
            if a["d"] is not None: c["d"].append(a["d"])
print("| Source | Borough | Records | Placed | Same lot as the City's own | Median ft from the record's own point |")
print("|---|---|---|---|---|---|")
for (s, b), c in sorted(S.items(), key=lambda kv: (kv[0][0], kv[0][1] == "All", kv[0][1])):
    d = sorted(c["d"])
    print(f"| {s} | {b} | {c['n']:,} | {100 * c['found'] / c['n']:.1f}% | "
          f"{f'{100 * c['same'] / c['city']:.1f}%' if c['city'] else '–'} | {round(d[len(d) // 2]) if d else '–'} |")

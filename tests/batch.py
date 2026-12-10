"""Run every row of a CSV through Geosupport. Runs inside the Geosupport image, no network:

  docker compose run --rm -T --entrypoint python geosupport tests/batch.py < data/in.csv > data/out.csv

kind address: a = the whole address as written (free-form), borough first, then ZIP.
kind parts:   a = house number, b = street (one cleaned reading), c = the rule that made it.
kind corner:  a and b = the two streets (function 2). Streets that cross twice are tried with
              each compass direction; score.py keeps the one nearest the record's own point.
kind block:   a between b and c (function 3)."""
import csv, logging, re, sys
from geosupport import Geosupport, GeosupportError

logging.disable(logging.CRITICAL)
g = Geosupport()
out = csv.writer(sys.stdout)
out.writerow(["id", "kind", "ok", "bbl", "bin", "lon", "lat", "x", "y", "note"])


def split(t):
    """House number apart from the street: free-form text is cut at 32 characters."""
    m = re.match(r"^\s*(\d[\d-]*[A-Z]?)\s+(\D.*|\d+\s*(?:ST|ND|RD|TH|AVE|AVENUE|STREET|ROAD|PLACE|DRIVE)\b.*)$", t, re.I)
    return {"house_number": m[1], "street_name": m[2]} if m else {"street_name": t}


def call(kind, r, **where):
    if kind == "address": return g.address(**split(r["a"]), **where)
    if kind == "parts": return g.address(**({"house_number": r["a"]} if r["a"] else {}), street_name=r["b"], **where)
    if kind == "corner": return g.intersection(street_name_1=r["a"], street_name_2=r["b"], **where)
    return g.street_segment(street_name_1=r["a"], street_name_2=r["b"], street_name_3=r["c"], **where)


def write(r, res, note):
    bbl = res.get("BOROUGH BLOCK LOT (BBL)")
    xy = res.get("SPATIAL COORDINATES") if isinstance(res.get("SPATIAL COORDINATES"), dict) else {}
    out.writerow([r["id"], r["kind"], 1, bbl.get("BOROUGH BLOCK LOT (BBL)") if isinstance(bbl, dict) else bbl or "",
                  re.sub(r"^\d000000$", "", res.get("Building Identification Number (BIN) of Input Address or NAP", "")),  # n000000 = no building
                  res.get("Longitude", ""), res.get("Latitude", ""), xy.get("X Coordinate", ""), xy.get("Y Coordinate", ""), note])


for r in csv.DictReader(sys.stdin):
    places = [{"borough_code": r["boro"]}] if r["boro"] else []
    if r["zip"].isdigit() and r["kind"] in ("address", "parts"):  # only function 1B takes a ZIP
        places.append({"zip_code": r["zip"]})
    msg = "no borough"
    for where in places:
        try:
            write(r, call(r["kind"], r, **where), r["c"] if r["kind"] == "parts" else "")
            break
        except GeosupportError as e:
            msg = str(e)
            if r["kind"] == "corner" and "INTERSECT TWICE" in msg:
                found = False
                for d in "NSEW":
                    try: write(r, call("corner", r, compass_direction=d, **where), "compass " + d); found = True
                    except GeosupportError: pass
                if found: break
            if r["kind"] in ("address", "parts") and "NOT RECOGNIZED" in msg and (hn := split(r["a"]) if r["kind"] == "address" else {"house_number": r["a"], "street_name": r["b"]}).get("house_number"):
                # Geosupport lists nearby names; only ones sharing the first word, kept by score.py within 1,000 ft
                first = hn["street_name"].split()[0].upper()
                for s in e.result.get("List of Street Names") or []:
                    if s.split()[0] == first:
                        try: write({**r, "kind": "parts"}, g.address(house_number=hn["house_number"], street_name=s, **where), "similar " + s)
                        except GeosupportError: pass
    else:
        out.writerow([r["id"], r["kind"], 0, "", "", "", "", "", "", msg[:120]])

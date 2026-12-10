"""Run every row of a CSV through Geosupport. Runs inside the Geosupport image, no network:

  docker compose run --rm -T --entrypoint python geosupport tests/batch.py < data/in.csv > data/out.csv

kind address: a = the whole address as written (free-form), borough first, then ZIP.
kind parts:   a = house number, b = street (one cleaned reading), c = the rule that made it.
kind corner:  a and b = the two streets (function 2). Streets that cross twice are tried with
              each compass direction; score.py keeps the one nearest the record's own point.
kind block:   a between b and c (function 3)."""
import csv, logging, sys
from geosupport import Geosupport, GeosupportError

logging.disable(logging.CRITICAL)
g = Geosupport()
out = csv.writer(sys.stdout)
out.writerow(["id", "kind", "ok", "bbl", "bin", "lon", "lat", "x", "y", "note"])


def call(kind, r, **where):
    if kind == "address": return g.address(street_name=r["a"], **where)
    if kind == "parts": return g.address(house_number=r["a"], street_name=r["b"], **where)
    if kind == "corner": return g.intersection(street_name_1=r["a"], street_name_2=r["b"], **where)
    return g.street_segment(street_name_1=r["a"], street_name_2=r["b"], street_name_3=r["c"], **where)


def write(r, res, note):
    bbl = res.get("BOROUGH BLOCK LOT (BBL)")
    xy = res.get("SPATIAL COORDINATES") if isinstance(res.get("SPATIAL COORDINATES"), dict) else {}
    out.writerow([r["id"], r["kind"], 1, bbl.get("BOROUGH BLOCK LOT (BBL)") if isinstance(bbl, dict) else bbl or "",
                  res.get("Building Identification Number (BIN) of Input Address or NAP", ""),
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
    else:
        out.writerow([r["id"], r["kind"], 0, "", "", "", "", "", "", msg[:120]])

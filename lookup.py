"""Look up one NYC place with the City's Geosupport and print its answer as JSON.

  lookup.py address MN 125 "Worth St"          # Function 1B: address or place name
  lookup.py corner  QN "126 St" "Roosevelt Av"  # Function 2: two streets that cross
  lookup.py block   MN "Madison Av" "E 51 St" "E 52 St"  # Function 3: one street between two cross streets

Borough: MN, BX, BK, QN, SI. Exit 1 with Geosupport's own message when it can't match.
"""
import json
import sys

from geosupport import Geosupport, GeosupportError

USAGE = __doc__.strip()
CALLS = {
    "address": (3, lambda g, b, a: g.address(borough_code=b, house_number=a[0], street_name=a[1])),
    "corner": (3, lambda g, b, a: g.intersection(borough_code=b, street_name_1=a[0], street_name_2=a[1])),
    "block": (4, lambda g, b, a: g.street_segment(borough_code=b, street_name_1=a[0], street_name_2=a[1], street_name_3=a[2])),
}


def main(argv):
    if len(argv) < 2 or argv[0] not in CALLS or len(argv) != CALLS[argv[0]][0] + 1:
        sys.exit(USAGE)
    try:
        print(json.dumps(CALLS[argv[0]][1](Geosupport(), argv[1], argv[2:]), indent=1))
    except GeosupportError as e:
        print(json.dumps({"not_found": str(e), "geosupport": e.result}, indent=1))
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])

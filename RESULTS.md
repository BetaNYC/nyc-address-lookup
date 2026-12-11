# Results

**Report generated:** 2026-12-09
**Data current as of:** 2026-12-09 (all three sources pulled that day)
**Geosupport:** `nycplanning/docker-geosupport:26.4.0`, run with no network

## What we tested

| Source | Dataset | Records | Why |
|---|---|---|---|
| NY State Liquor Authority licenses, five boroughs | [data.ny.gov `9s3h-dpkz`](https://data.ny.gov/d/9s3h-dpkz) | 24,727 | The hardest address text we have: typed by hand, ranges, unit text, airports |
| 311 service requests since 2026-11-15, up to 10,000 of each location type | [NYC Open Data `erm2-nwe9`](https://data.cityofnewyork.us/d/erm2-nwe9) | 22,934 | Addresses, corners, blocks between two streets and place names, each with the City's own lot (BBL) and point |
| NYPD motor vehicle collisions since 2026-09-01 | [NYC Open Data `h9gi-nx95`](https://data.cityofnewyork.us/d/h9gi-nx95) | 17,292 with a corner or an address (of 20,000) | Mid-block addresses and street corners |

How to run it again: `tests/fetch.sh`, `tests/make_input.py`, `tests/batch.py`, `tests/score.py`
(see the README). Liquor licenses also used the cleanup readings from SLAM's PAD matcher
(`--slam`, [BetaNYC/SLAM](https://github.com/BetaNYC/SLAM) at `b0c262d`), plus our own in
`tests/fixes.py`.

## Share of records placed

| Source | Borough | Records | Placed | Same lot as the City's own | Median ft from the record's own point |
|---|---|---|---|---|---|
| 311 address | Bronx | 2,032 | 100.0% | 99.8% | 100 |
| 311 address | Brooklyn | 3,332 | 100.0% | 99.7% | 95 |
| 311 address | Manhattan | 2,053 | 100.0% | 99.9% | 104 |
| 311 address | Queens | 2,313 | 100.0% | 100.0% | 129 |
| 311 address | Staten Island | 270 | 100.0% | 99.2% | 88 |
| 311 address | All | 10,000 | 100.0% | 99.8% | 102 |
| 311 block | Bronx | 332 | 95.5% | – | – |
| 311 block | Brooklyn | 805 | 98.0% | – | – |
| 311 block | Manhattan | 583 | 96.9% | – | – |
| 311 block | Queens | 911 | 94.2% | – | – |
| 311 block | Staten Island | 142 | 100.0% | – | – |
| 311 block | no borough | 13 | 0.0% | – | – |
| 311 block | All | 2,786 | 95.9% | – | – |
| 311 corner | Bronx | 1,275 | 94.7% | – | 0 |
| 311 corner | Brooklyn | 2,538 | 97.7% | – | 0 |
| 311 corner | Manhattan | 2,603 | 98.6% | – | 0 |
| 311 corner | Queens | 2,809 | 95.3% | – | 0 |
| 311 corner | Staten Island | 761 | 99.3% | – | 0 |
| 311 corner | no borough | 14 | 0.0% | – | – |
| 311 corner | All | 10,000 | 96.8% | – | 0 |
| 311 place name | Bronx | 22 | 100.0% | 100.0% | 213 |
| 311 place name | Brooklyn | 25 | 100.0% | 100.0% | 33 |
| 311 place name | Manhattan | 65 | 100.0% | 100.0% | 76 |
| 311 place name | Queens | 34 | 91.2% | 96.7% | 257 |
| 311 place name | Staten Island | 2 | 100.0% | 100.0% | 3365 |
| 311 place name | All | 148 | 98.0% | 99.2% | 97 |
| NYPD crash address | Bronx | 1,061 | 99.5% | – | 47 |
| NYPD crash address | Brooklyn | 2,053 | 99.9% | – | 41 |
| NYPD crash address | Manhattan | 1,219 | 99.4% | – | 48 |
| NYPD crash address | Queens | 1,504 | 99.7% | – | 38 |
| NYPD crash address | Staten Island | 218 | 100.0% | – | 37 |
| NYPD crash address | no borough | 176 | 0.0% | – | – |
| NYPD crash address | All | 6,231 | 96.9% | – | 43 |
| NYPD crash corner | Bronx | 1,632 | 93.5% | – | 1 |
| NYPD crash corner | Brooklyn | 3,461 | 98.0% | – | 1 |
| NYPD crash corner | Manhattan | 2,066 | 98.3% | – | 1 |
| NYPD crash corner | Queens | 3,117 | 92.7% | – | 1 |
| NYPD crash corner | Staten Island | 412 | 97.8% | – | 1 |
| NYPD crash corner | no borough | 373 | 0.0% | – | – |
| NYPD crash corner | All | 11,061 | 92.6% | – | 1 |
| liquor license | Bronx | 2,340 | 99.1% | – | 94 |
| liquor license | Brooklyn | 6,351 | 99.7% | – | 83 |
| liquor license | Manhattan | 9,935 | 99.6% | – | 93 |
| liquor license | Queens | 5,294 | 98.9% | – | 86 |
| liquor license | Staten Island | 807 | 99.1% | – | 84 |
| liquor license | All | 24,727 | 99.4% | – | 87 |

"Same lot as the City's own": for 311, how often Geosupport's lot (BBL) equals the lot 311
recorded. "Median ft": distance from Geosupport's point to the point the source published.
Corners land within about 1 ft of the source's point, so 311 and NYPD appear to use the same
geocoder for corners.

## The address file, refereed by Geosupport

Updated 2026-12-09, with the file's own cleanup (PAD 26d, LION 26D). The address file
(`addressfile/`, PAD plus LION street corners, in SQLite, read on the user's own computer) against
Geosupport, on the same rows **as written**: the file cleans the text itself, Geosupport gets it
raw. "Agree" means the same lot for an address, within 300 ft for a corner. The last column checks
the rows only the file placed against the record's own map point.

| Source | Kind | Rows | Geosupport placed | Address file placed | Agree, when both placed | …file gave one answer (else it asks which) | File placed, Geosupport did not | …of those, within 1,000 ft of the record's own point |
|---|---|---|---|---|---|---|---|---|
| 311 address | address | 10,000 | 98.1% | 98.2% | 99.9% | 100.0% | 13 | 100.0% of 13 |
| 311 corner | corner | 10,000 | 96.9% | 98.3% | 100.0% | 93.1% | 172 | 100.0% of 10 |
| 311 place name | address | 148 | 80.4% | 76.4% | 100.0% | 100.0% | 3 | 100.0% of 3 |
| NYPD crash address | address | 6,231 | 93.6% | 96.3% | 99.9% | 100.0% | 178 | 96.6% of 176 |
| NYPD crash corner | corner | 11,061 | 92.6% | 98.4% | 100.0% | 94.1% | 720 | 100.0% of 706 |
| liquor license | address | 24,728 | 90.2% | 97.3% | 99.9% | 100.0% | 1818 | 98.8% of 1767 |

- **Liquor licenses:** 90.0% placed before the cleanup, 97.3% after, with agreement unchanged.
  The cleanup rules came from looking at these same rows, so a fresh sample is the fair test.
- **Street corners:** about 6% of corner answers name more than one crossing (streets that cross
  twice, or a wide street drawn as several roadbeds more than 300 ft apart). The lookup then asks
  which one. Where both placed a corner, the file's answers included Geosupport's.
- **Place names:** still behind Geosupport (76.4% vs 80.4%). Most misses are parks, bridges and
  waterfront names PAD doesn't list. Airports and piers now read as the airport or the pier.
- **NYPD crash addresses:** the file placed 178 that Geosupport did not; a few land more than
  1,000 ft from the crash's own point. Check them before trusting a crash address the file alone
  placed.

## Compared with our PAD matcher

The PAD matcher (SLAM's `pipeline/slam_pipeline/padmatch.py`, all rules) finds buildings only.
It cannot place corners or blocks.

| Source | Borough | PAD matcher | Geosupport |
|---|---|---|---|
| Liquor licenses | Queens | 92.8% | 98.9% |
| Liquor licenses | All | 97.4% | 99.4% |
| 311 addresses | Queens | 97.3% | 100.0% |
| 311 addresses | All | 99.0% | 100.0% |
| 311 place names | All | 77.0% | 98.0% |
| NYPD crash addresses | All | 93.4% | 96.9% |

When both found a lot for a liquor license, they agreed 99.9% of the time.

## What it takes to get these numbers

- **Clean the text first.** On raw liquor-license text Geosupport placed only 93.1%. Ranges
  like `244 246 4TH AVE` stop it. The PAD matcher's cleanup readings fix most of these.
- **A safety rule for cleaned readings.** A reading that could move to another building must
  land within 1,000 ft of the record's own point. Without it, raw `21 37 BROADWAY` (Queens)
  matched 21 Broadway in Manhattan, about 9 miles away.
- **Streets that cross twice** (`3 AVE` and `E 165 ST`) need a compass direction. We try
  each one and keep the crossing nearest the record's own point (within 500 ft).
- **ZIP when the borough is wrong or missing.** Only address lookups take a ZIP.
- **House number apart from the street.** Free-form text is cut at 32 characters, so
  `2570 ADAM CLAYTON POWELL JR BOULEVARD` failed until the number went in its own field.
- **Other names for places** (`tests/fixes.py`): `JFK TERMINAL 7`, `LAGUARDIA AIRPORT`,
  `PENN STATION`, `PIER 83`. Geosupport knows these, not `JFK INTL AIRPT TERM 7`.
  LaGuardia has no terminal names, so every LaGuardia license lands on one airport point.
- **Similar street names.** When Geosupport doesn't know a street it lists nearby names
  (`WEBSTER HOUSES` for `WEBSTER AVE`). We try the ones that share the first word, keep one only
  within 1,000 ft of the record's own point, and never without a point.
- **No placeholder buildings.** A building number like `4000000` means "no building"
  (airports, beaches), so we drop it and keep the point.

## Still not placed

- Records with no borough (NYPD crashes leave it blank for about 3%) and corners or blocks
  without one: Geosupport needs a borough for those.
- Streets that cross more than twice (`LINDEN BOULEVARD` and `I 678`): Geosupport needs a
  node number.
- About 150 liquor licenses. Some are outside the five boroughs but filed under a city
  county (Long Island, Westchester, upstate). Geosupport covers only the five boroughs.
  Others need a street-name typo fix or a nearby house number. Work on these continues in [#4](https://github.com/BetaNYC/nyc-address-lookup/issues/4).

## Speed

The first run: about 95,000 lookups in 44 seconds on an Intel Mac running Colima.

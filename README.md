# nyc-address-lookup

Find where a New York City place is: an address, a street corner, or a block between two
cross streets. It uses **Geosupport**, the City's own geocoder from the NYC Department of
City Planning, so vanity addresses ("1 Bankers Trust Plaza"), Queens hyphenated house
numbers ("104-30 Roosevelt Ave") and named places are handled the City's way.

**Status: early test.** We are measuring how well Geosupport matches real addresses, borough
by borough, before any BetaNYC tool depends on it. Plan: issue #1.

## Run it

Needs Docker on an Intel (amd64) machine, or a Mac running [Colima](https://github.com/abiosoft/colima).

```sh
docker compose run --rm geosupport address MN 125 "Worth St"
docker compose run --rm geosupport corner  QN "126 St" "Roosevelt Av"
docker compose run --rm geosupport block   MN "Madison Av" "E 51 St" "E 52 St"
```

Prints Geosupport's full answer as JSON (BBL, BIN, coordinates, districts). When it can't
match, it prints Geosupport's message and exits 1. It never guesses.

The image is NYC Planning's [`nycplanning/docker-geosupport`](https://hub.docker.com/r/nycplanning/docker-geosupport),
built from [NYCPlanning/data-engineering](https://github.com/NYCPlanning/data-engineering);
the Python calls come from [`python-geosupport`](https://github.com/ishiland/python-geosupport).
This repo contains none of Geosupport itself.

## The address file (no Docker, no server)

BetaNYC's MCP servers look addresses up in one SQLite file on the user's own computer. Nothing
is sent anywhere. The file is built from NYC Planning's address directory (PAD) and its LION
street map. Geosupport is the referee: `tests/referee.ts` scores the file against it. Plan: #11.

```sh
addressfile/make.sh          # downloads PAD and LION once, builds ~/.cache/betanyc/address/nyc-addresses.sqlite
node addressfile/find_address.ts ~/.cache/betanyc/address/nyc-addresses.sqlite "E 161 St & Grand Concourse, Bronx"
node addressfile/find_address.ts   # self-check
```

It finds street addresses, street corners (from LION) and PAD's named places ("Penn Station").
It does not clean up messy text the way Geosupport does. MCP servers copy
`addressfile/find_address.ts`; change it here first.

## Test it

Results so far: [RESULTS.md](RESULTS.md).

```sh
tests/fetch.sh                                   # public open data into data/ (git-ignored)
python tests/make_input.py [--slam ../SLAM]      # data/in.csv and data/points.csv
docker compose run --rm -T --entrypoint python geosupport tests/batch.py < data/in.csv > data/out.csv
uv run --with pyproj python tests/score.py       # table by source and borough
uv run --with pyproj python tests/to_lonlat.py    # data/out_ll.csv: corner answers in lon/lat
node tests/referee.ts                             # the address file vs Geosupport, row by row
```

## Rules for this repo

- **Never run this as a public web service.** It runs on your own machine with no network
  (`network_mode: none`). Searches can be people's home addresses.
- **No logs, no search history** in the repo.
- **Test cases are address text plus where it came from** (`tests/cases.csv`). No names,
  no complaint text, no dates.

## Why not write our own matcher?

We tried. Matching against the City's address file (PAD) gets about 97% of restaurant
addresses, but misses more in Queens and has no street corners, mid-block locations or
vanity addresses. Geosupport already does all of those. Our PAD matcher lives in
[SLAM](https://github.com/BetaNYC/SLAM) (`pipeline/slam_pipeline/padmatch.py`).

## Data and credit

Geosupport and its data: NYC Department of City Planning,
[Geosupport Desktop Edition](https://www.nyc.gov/site/planning/data-maps/open-data.page#geocoding_application)
and the [User Programming Guide](https://nycplanning.github.io/Geosupport-UPG/).

## License

Code: MIT (see `LICENSE`). Documentation: CC BY-SA 4.0.

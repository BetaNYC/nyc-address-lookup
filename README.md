# nyc-address-lookup

Find where a New York City place is: an address, a street corner, or a block between two
cross streets. It uses **Geosupport**, the City's own geocoder from the NYC Department of
City Planning, so vanity addresses ("1 Bankers Trust Plaza"), Queens hyphenated house
numbers ("104-30 Roosevelt Ave") and named places are handled the City's way.

**Status: early test.** We are measuring how well Geosupport matches real addresses, borough
by borough, before any BetaNYC tool depends on it. Plan: issue [#1](https://github.com/BetaNYC/nyc-address-lookup/issues/1).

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
street map. Geosupport is the referee, and `tests/referee.ts` scores the file against it. Plan: [#11](https://github.com/BetaNYC/nyc-address-lookup/issues/11).

```sh
addressfile/get.sh           # download the ready-made file (about 52 MB) from this repo's newest release
addressfile/make.sh          # or build it yourself: downloads PAD and LION once, builds in about 15 seconds
node addressfile/find_address.ts ~/.cache/betanyc/address/nyc-addresses.sqlite "E 161 St & Grand Concourse, Bronx"
node addressfile/find_address.ts   # self-check
```

Both write `~/.cache/betanyc/address/nyc-addresses.sqlite` (about 190 MB). It finds street
addresses, street corners (from LION) and PAD's named places ("Penn Station"). It cleans up common
messy text from public records: number ranges (`2261-2263`), letters on house numbers (`3411A`),
floors and units, number words (`ONE EAST 161ST ST`), short forms (`GRAND CONC`, `KINGS HGWY`),
a wrong borough when the ZIP is right, and airport terminals and piers (`JFK INTL AIRPT TERM 7`
reads as JFK). MCP servers copy `addressfile/find_address.ts`; change it here first.

To publish a new file after a PAD or LION release: build it, run the self-check and
`node tests/referee.ts`, then `addressfile/release.sh`. A person runs that step.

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

## AI use in this project

BetaNYC uses AI tools openly and with human accountability. The code, tests and documentation
here were written by AI agents (Anthropic's Claude) working under the direction and review of
BetaNYC staff. A staff member set the plan (issues [#1](https://github.com/BetaNYC/nyc-address-lookup/issues/1) and [#11](https://github.com/BetaNYC/nyc-address-lookup/issues/11)), approved every commit and pull
request, and decided every merge.

What that means for the answers:

- **No answer is AI-generated.** `find_address.ts` looks text up in the address file with plain
  rules written in the code. No AI model runs when it looks up an address, and nothing guesses a
  location.
- **The address file is built from the City's own files.** `addressfile/build.py` builds it the
  same way every time from NYC Planning's PAD and LION. Every change BetaNYC makes to that data is
  listed in the file itself ("BetaNYC modified this data").
- **It is checked against the City's own geocoder.** `tests/referee.ts` scores the file against
  Geosupport on public records, and `RESULTS.md` reports what it gets right and wrong.
- **Test data is public open data**, kept as place text and its source only.

Questions about our approach: lab@beta.nyc.

## License

- **Code** (`addressfile/`, `tests/`, `lookup.py`): [MIT](LICENSE).
- **Documentation, test results and the address file BetaNYC builds**: [Creative Commons
  Attribution-ShareAlike 4.0](LICENSE-DATA). Reuse and adapt with credit to BetaNYC, and share
  adaptations under the same license.

PAD, LION and Geosupport are NYC Department of City Planning's public data and software; these
licenses cover BetaNYC's work on top of them.

# nyc-address-lookup

Find where a New York City place is: a street address, a street corner, a block between two
cross streets, or a named place like "Penn Station". You get back the building (BIN), the tax
lot (BBL) and a map point.

There are two tools here, both built on the City's own data:

- **The address file**: one SQLite file you keep on your own computer, plus a small lookup
  script. It needs no Docker or server, and nothing you search leaves your computer. BetaNYC's MCP
  servers use it.
- **Geosupport**: the City's own geocoder, from the NYC Department of City Planning, run in
  Docker. We use it to check the address file, row by row.

**Status:** the address file is BetaNYC's standard address lookup for the MCP servers we build
(decided 2026-12-09 in [#6](https://github.com/BetaNYC/nyc-address-lookup/issues/6), built in [#11](https://github.com/BetaNYC/nyc-address-lookup/issues/11)). We are
still reviewing it before our websites use it. Overall plan: issue [#1](https://github.com/BetaNYC/nyc-address-lookup/issues/1).

## Where to find things

| What | Where |
|---|---|
| The address file itself (`nyc-addresses.sqlite`) | **Not in this repo.** It is too big for git, so it is a download on the [Releases page](https://github.com/BetaNYC/nyc-address-lookup/releases/latest). `addressfile/get.sh` fetches it for you |
| The lookup script | [`addressfile/find_address.ts`](addressfile/find_address.ts) |
| How the file is built | [`addressfile/build.py`](addressfile/build.py), run by [`addressfile/make.sh`](addressfile/make.sh) |
| Geosupport lookup | [`lookup.py`](lookup.py) and [`compose.yml`](compose.yml) |
| Tests | [`tests/`](tests/) |
| Test results, by source and borough | [RESULTS.md](RESULTS.md) |
| Plans, decisions and open questions | [Issues](https://github.com/BetaNYC/nyc-address-lookup/issues) |

### Releases and tags

Each release holds one address file, `nyc-addresses.sqlite.gz` (about 52 MB). Its tag names the
two City files it was built from: `address-file-pad<PAD release>-lion<LION release>`. For example,
[`address-file-pad26d-lion26d`](https://github.com/BetaNYC/nyc-address-lookup/releases/tag/address-file-pad26d-lion26d)
is built from PAD 26d and LION 26D.

`addressfile/get.sh` always downloads the newest release. To pin an older one, set `URL` to that
release's download link.

## Use the address file (no Docker)

Needs a current [Node.js](https://nodejs.org/) (tested on Node 26). It uses Node's built-in SQLite and runs the TypeScript file as-is.

```sh
addressfile/get.sh                 # download the newest file to ~/.cache/betanyc/address/nyc-addresses.sqlite
node addressfile/find_address.ts   # self-check: prints "ok"
node addressfile/find_address.ts ~/.cache/betanyc/address/nyc-addresses.sqlite "E 161 St & Grand Concourse, Bronx"
```

The file unzips to about 190 MB. It is built from NYC Planning's address directory (PAD) and its
LION street map. It finds street addresses, street corners (from LION) and PAD's named places
("Penn Station"). It also cleans up messy text from public records:

- number ranges (`2261-2263`) and letters on house numbers (`3411A`)
- floors and units, and number words (`ONE EAST 161ST ST`)
- short forms (`GRAND CONC`, `KINGS HGWY`)
- a wrong borough when the ZIP is right
- airport terminals and piers (`JFK INTL AIRPT TERM 7` reads as JFK)

BetaNYC's MCP servers copy `addressfile/find_address.ts`. Change it here first, then copy it.

### Build the file yourself

```sh
addressfile/make.sh   # downloads PAD and LION once (about 750 MB), then builds the file
```

Needs [uv](https://docs.astral.sh/uv/). It writes the same path as `get.sh`. LION's release is
set with `LION=26d` (or the newest).

### Publish a new file

After NYC Planning puts out a new PAD or LION: build the file, run the self-check and
`node tests/referee.ts`, then `addressfile/release.sh`. That makes a new release and tag. A
person runs that step.

## Use Geosupport (Docker)

Needs Docker on an Intel (amd64) machine, or a Mac running [Colima](https://github.com/abiosoft/colima).

```sh
docker compose run --rm geosupport address MN 125 "Worth St"
docker compose run --rm geosupport corner  QN "126 St" "Roosevelt Av"
docker compose run --rm geosupport block   MN "Madison Av" "E 51 St" "E 52 St"
```

It prints Geosupport's full answer as JSON (BBL, BIN, coordinates, districts). When it can't
find a match, it prints Geosupport's message and exits 1. It never guesses.

The image is NYC Planning's [`nycplanning/docker-geosupport`](https://hub.docker.com/r/nycplanning/docker-geosupport),
built from [NYCPlanning/data-engineering](https://github.com/NYCPlanning/data-engineering).
The Python calls come from [`python-geosupport`](https://github.com/ishiland/python-geosupport),
which is inside the image. This repo contains none of Geosupport itself.

## Test it

Results so far: [RESULTS.md](RESULTS.md).

```sh
tests/fetch.sh                                   # public open data into data/ (git-ignored)
python tests/make_input.py [--slam ../SLAM]      # data/in.csv and data/points.csv
docker compose run --rm -T --entrypoint python geosupport tests/batch.py < data/in.csv > data/out.csv
uv run --with pyproj python tests/score.py       # table by source and borough
uv run --with pyproj python tests/to_lonlat.py   # data/out_ll.csv: corner answers in lon/lat
node tests/referee.ts                            # the address file vs Geosupport, row by row
```

`--slam` is optional. It adds the cleanup rules from the PAD matcher in
[BetaNYC/SLAM](https://github.com/BetaNYC/SLAM) (`pipeline/slam_pipeline/padmatch.py`), so it
needs a SLAM checkout next to this one. RESULTS.md names the SLAM commit we used.

## Rules for this repo

- **Never run this as a public web service.** It runs on your own machine. Geosupport runs with
  no network (`network_mode: none`). Searches can be people's home addresses.
- **No logs, no search history** in the repo.
- **Test cases are address text plus where it came from** (`tests/cases.csv`). No names,
  no complaint text, no dates.

## Data and credit

- **PAD** (Property Address Directory) and **LION** (the City's street map): NYC Department of
  City Planning. `addressfile/make.sh` shows where each is downloaded from.
- **Geosupport** and its data: NYC Department of City Planning,
  [Geosupport Desktop Edition](https://www.nyc.gov/site/planning/data-maps/open-data.page#geocoding_application)
  and the [User Programming Guide](https://nycplanning.github.io/Geosupport-UPG/).
- **Test data**: NY State Liquor Authority licenses, NYC 311 service requests and NYPD motor
  vehicle collisions, all public open data. Links in [RESULTS.md](RESULTS.md).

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

## About BetaNYC

[BetaNYC](https://beta.nyc) builds and maintains this project. We're New York's civic technology
and open data community, founded in 2008, and we work to improve lives in New York through civic
design, technology, and data.

We run public events, meetups, and hands-on data classes all year, including
[NYC School of Data](https://www.schoolofdata.nyc/) and [CityCamp NYC](https://citycamp.nyc).
See what's coming up on our [events calendar](https://www.beta.nyc/events/).

### Building on this? Tell us!

If you build something with this project, we'd love to hear about it, and we can help other New
Yorkers find it. [Subscribe to our weekly newsletter](https://beta.nyc/newsletter), or
[send us a link](https://www.beta.nyc/newsletter-inbox/) for an upcoming issue.

### Contributing

Issues and pull requests are welcome. Found a wrong answer? Open an
[issue](https://github.com/BetaNYC/nyc-address-lookup/issues) with the address text and where it
came from, but never a person's name or home address.

### Support our work

This project is free. Freedom isn't free. [Become a Beta Builder](https://beta.nyc/donate/).

## License

- **Code** (`addressfile/`, `tests/`, `lookup.py`): [MIT](LICENSE).
- **Documentation, test results and the address file BetaNYC builds**: [Creative Commons
  Attribution-ShareAlike 4.0](LICENSE-DATA). Reuse and adapt with credit to BetaNYC, and share
  adaptations under the same license.

PAD, LION and Geosupport are NYC Department of City Planning's public data and software. These
licenses cover BetaNYC's work on top of them.

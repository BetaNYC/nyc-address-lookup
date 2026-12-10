"""Build the address file: one SQLite file that finds NYC addresses, street corners and named
places on the user's own computer, with no Docker and no server.

  uv run --with duckdb --with pyogrio --with geopandas --with pyarrow python -I addressfile/build.py \
      PAD LION_GDB LION_RELEASE OUT.sqlite

PAD:         NYC Planning's normalized PAD file (the one GeoSearch is built from): the CSV as
             downloaded, or a Parquet copy with bbl, bin and version as columns.
LION_GDB:    NYC Planning's LION street map (lion/lion.gdb from the release zip), and its
             release name (26D).

Inside the file:
  street(id, name) + address(street, number, boro, zip, lat, lon, bin, bbl)   from PAD;
                                                          address lat/lon are millionths of a degree
  place(boro, name, zip, lat, lon, bin, bbl)              PAD's named places ("PENN STATION")
  corner(node, boro, lat, lon) + corner_name(node, street) from LION: two or more streets meet
  word(long, short)                                       how street words are shortened
  meta(key, value)                                        releases, date built, sources

Streets are stored shortened (see WORDS and norm()); find_address.ts shortens what people type
the same way, reading the word table from this file. Geosupport is not needed to build it:
tests/referee.ts scores lookups from this file against Geosupport's answers.
"""
import datetime, os, re, sqlite3, sys

import duckdb, pyogrio

# Street words and their short forms. Both sides (this file and find_address.ts) use this table.
WORDS = {
    "STREET": "ST", "STR": "ST", "SAINT": "ST", "AVENUE": "AVE", "AV": "AVE", "AVN": "AVE",
    "ROAD": "RD", "PLACE": "PL", "DRIVE": "DR", "BOULEVARD": "BLVD", "BLV": "BLVD", "BL": "BLVD",
    "LANE": "LN", "COURT": "CT", "TERRACE": "TER", "TERR": "TER", "PARKWAY": "PKWY", "PKY": "PKWY",
    "EXPRESSWAY": "EXPY", "EXPWY": "EXPY", "EXPRESSWY": "EXPY", "TURNPIKE": "TPKE", "TPK": "TPKE",
    "HIGHWAY": "HWY", "SQUARE": "SQ", "PLAZA": "PLZ", "CIRCLE": "CIR", "CRESCENT": "CRES",
    "BRIDGE": "BR", "BRG": "BR", "BRDG": "BR", "BROADWAY": "BWAY", "BDWY": "BWAY", "BWY": "BWAY",
    "CONCOURSE": "CONC", "CONCSE": "CONC", "EXTENSION": "EXT", "EXP": "EXPY", "HGWY": "HWY",
    "HEIGHTS": "HTS", "SQR": "SQ", "JUNIOR": "JR", "LOOP": "LOOP", "WALK": "WALK",
    "EAST": "E", "WEST": "W", "NORTH": "N", "SOUTH": "S", "FORT": "FT", "MOUNT": "MT",
    "FIRST": "1", "SECOND": "2", "THIRD": "3", "FOURTH": "4", "FIFTH": "5", "SIXTH": "6",
    "SEVENTH": "7", "EIGHTH": "8", "NINTH": "9", "TENTH": "10", "ELEVENTH": "11", "TWELFTH": "12",
}


def norm(s):
    """Shorten a street name: upper case, no punctuation, WORDS applied, 3RD -> 3."""
    out = []
    for w in re.sub(r"[^A-Z0-9 ]", " ", (s or "").upper()).split():
        w = re.sub(r"^(\d+)(ST|ND|RD|TH)$", r"\1", w)
        out.append(WORDS.get(w, w))
    return " ".join(out)


def main(pad, gdb, lion_release, out):
    if os.path.exists(out):
        sys.exit(f"{out} already exists; move it first")
    db = duckdb.connect()
    db.create_function("norm", norm, ["VARCHAR"], "VARCHAR")
    db.sql("INSTALL spatial; LOAD spatial;")
    if pad.endswith(".csv"):  # the City's file as downloaded: bbl, bin and version sit in a JSON column
        db.sql(f"""create view pad as select name, number, street, zipcode, lon, lat,
            addendum_json_pad->>'$.bbl' bbl, addendum_json_pad->>'$.bin' bin, addendum_json_pad->>'$.version' version
            from read_csv('{pad}', all_varchar = true)""")
    else:
        db.sql(f"create view pad as select * from '{pad}'")
    pad_version = db.execute("select any_value(version) from pad").fetchall()[0][0]

    # Addresses: one row per borough, street and house number. A street name has many spellings
    # in PAD (from the Street Name Dictionary); after shortening, duplicates collapse.
    db.sql(f"""create table address as
      select cast(left(bbl, 1) as int) boro, s.short street, upper(number) number,
             any_value(zipcode) zip, any_value(cast(lat as double)) lat, any_value(cast(lon as double)) lon,
             min(cast(bin as bigint)) bin, min(cast(bbl as bigint)) bbl
      from pad p join (select street, norm(street) short from (select distinct street from pad)) s using (street)
      where number is not null and number <> '' and left(bbl, 1) between '1' and '5'
      group by all""")
    db.sql(f"""create table place as
      select cast(left(bbl, 1) as int) boro, s.short name, any_value(zipcode) zip,
             any_value(cast(lat as double)) lat, any_value(cast(lon as double)) lon,
             min(cast(bin as bigint)) bin, min(cast(bbl as bigint)) bbl
      from pad p join (select street, norm(street) short from (select distinct street from pad)) s using (street)
      where (number is null or number = '') and left(bbl, 1) between '1' and '5'
      group by all""")

    # Corners: LION nodes where two or more differently named, built streets meet (generic view),
    # with every name LION has for each street there (its altnames too). Recipe and traps:
    # betanyc-ai-workspace platform/runbooks/nyc-lion-street-map.md, sections 3 and 5.
    lion = pyogrio.read_dataframe(gdb, layer="lion", read_geometry=False, columns=[
        "Street", "FeatureTyp", "Status", "RW_TYPE", "SegmentTyp", "RB_Layer", "NodeIDFrom", "NodeIDTo",
        "LBoro", "RBoro", "Join_ID"])
    alt = pyogrio.read_dataframe(gdb, layer="altnames", read_geometry=False)
    node = pyogrio.read_dataframe(gdb, layer="node").to_crs(4326)
    node["lon"], node["lat"] = node.geometry.x, node.geometry.y
    node = node[["NODEID", "lon", "lat"]]
    db.register("lion", lion); db.register("alt", alt); db.register("node_df", node)
    db.sql("""create table seg as
      select cast(NodeIDFrom as int) a, cast(NodeIDTo as int) b, upper(trim(Street)) name, trim(Join_ID) jid,
             cast(coalesce(nullif(trim(cast(LBoro as varchar)), '0'), trim(cast(RBoro as varchar))) as int) boro
      from lion
      where trim(FeatureTyp) in ('0','6','C') and trim(Status) = '2'
        and (trim(RW_TYPE) in ('1','2','3','4','9') or (trim(SegmentTyp) = 'F' and trim(RW_TYPE) = '12'))
        and trim(RB_Layer) in ('G','B') and trim(coalesce(Street, '')) <> ''""")
    db.sql("""create table ends as
      select a node, name, jid, boro from seg union all select b, name, jid, boro from seg""")
    db.sql("""create table corner as
      select e.node, case when count(distinct boro) = 1 then any_value(boro) end boro,
             any_value(n.lat) lat, any_value(n.lon) lon
      from ends e join node_df n on n.NODEID = e.node
      group by e.node having count(distinct norm(e.name)) >= 2""")
    # A divided street's halves are named "DELANCEY ST N" and "DELANCEY ST S"; people type
    # "Delancey St", so each half also gets its name without the side.
    db.sql("""create table corner_name as
      with n as (select distinct e.node, norm(nm) street from (
        select node, name nm, jid from ends
        union all select e.node, upper(trim(x.Street)), e.jid from ends e join alt x on trim(x.Join_ID) = e.jid
      ) e semi join corner c on c.node = e.node
      where trim(coalesce(nm, '')) <> '')
      select * from n union
      select node, regexp_replace(street, ' (N|S|E|W|NB|SB|EB|WB)$', '') from n
      where regexp_matches(street, '^[A-Z0-9]+.* [A-Z]+ (N|S|E|W|NB|SB|EB|WB)$')""")

    # Smaller on disk: each street name stored once (street.id), points as whole millionths of a
    # degree (about 4 inches), and the table keyed by its lookup so it needs no separate index.
    db.sql("create table street as select row_number() over (order by street) id, street name from (select distinct street from address)")
    db.sql("""create table address_out as
      select s.id street, number, boro, try_cast(zip as int) zip, cast(round(lat * 1e6) as int) lat,
             cast(round(lon * 1e6) as int) lon, bin, bbl
      from address a join street s on s.name = a.street order by 1, 2, 3""")

    # Write SQLite through Python's own sqlite3: node:sqlite reads it with no extra package.
    con = sqlite3.connect(out)
    con.executescript("""
      create table street(id int primary key, name text);
      create table address(street int, number text, boro int, zip int, lat int, lon int, bin int, bbl int,
        primary key (street, number, boro)) without rowid;
      create table place(boro int, name text, zip text, lat real, lon real, bin int, bbl int);
      create table corner(node int primary key, boro int, lat real, lon real);
      create table corner_name(node int, street text);
      create table word(long text primary key, short text);
      create table meta(key text primary key, value text);""")
    for t, n in [("street", 2), ("address", 8), ("place", 7), ("corner", 4), ("corner_name", 2)]:
        r = db.execute(f"select * from {'address_out' if t == 'address' else t}")
        while rows := r.fetchmany(200_000):
            con.executemany(f"insert into {t} values ({','.join('?' * n)})", rows)
    con.executemany("insert into word values (?, ?)", WORDS.items())
    con.executemany("insert into meta values (?, ?)", [
        ("format", "2"), ("pad_release", pad_version), ("lion_release", lion_release),
        ("built", datetime.date.today().isoformat()),
        ("pad_source", "NYC Department of City Planning, Property Address Directory (PAD), normalized by NYC Planning Labs for GeoSearch: https://planninglabs.nyc3.digitaloceanspaces.com/geosearch-data/latest/labs-geosearch-pad-normalized.csv"),
        ("lion_source", "NYC Department of City Planning, LION street map: https://www.nyc.gov/content/planning/pages/resources/datasets/lion"),
        ("modified", "BetaNYC modified this data: street names shortened to one spelling, PAD's duplicate rows merged, street corners built from LION's nodes and street names, each half of a divided street also given its plain name, and points rounded to a millionth of a degree."),
    ])
    con.executescript("""
      create index street_key on street(name);
      create index place_key on place(name);
      create index corner_name_key on corner_name(street);
      vacuum;""")
    con.commit()
    for t in ["address", "place", "corner", "corner_name"]:
        print(t, con.execute(f"select count(*) from {t}").fetchall()[0][0])
    print("pad", pad_version, "lion", lion_release, "size MB", round(os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    assert norm("West 3rd Street") == "W 3 ST" and norm("Fifth Avenue") == "5 AVE"
    assert norm("St. Nicholas Ave.") == "ST NICHOLAS AVE" and norm("Roosevelt Av") == "ROOSEVELT AVE"
    assert norm("Grand Concourse") == norm("GRAND CONC") and norm("Kings Hgwy") == "KINGS HWY"
    main(*sys.argv[1:5])

#!/bin/sh
# Download NYC Planning's PAD and LION files once, then build the address file:
#   addressfile/make.sh            -> ~/.cache/betanyc/address/nyc-addresses.sqlite
# Needs uv (https://docs.astral.sh/uv/). About 750 MB of downloads, a minute or two to build.
# LION's release name is in its zip's name; set LION=26d (or the newest) as needed.
set -eu
C="${CACHE:-$HOME/.cache/betanyc}"
LION="${LION:-26d}"
UA="BetaNYC nyc-address-lookup (https://github.com/BetaNYC/nyc-address-lookup)"
OUT="$C/address/nyc-addresses.sqlite"
mkdir -p "$C/pad" "$C/lion/$LION" "$C/address"
PAD="$C/pad/labs-geosearch-pad-normalized.csv"
[ -s "$PAD" ] || curl -fL -A "$UA" -o "$PAD" https://planninglabs.nyc3.digitaloceanspaces.com/geosearch-data/latest/labs-geosearch-pad-normalized.csv
ZIP="$C/lion/$LION/nyclion_$LION.zip"
[ -s "$ZIP" ] || curl -fL -A "$UA" -o "$ZIP" "https://s-media.nyc.gov/agencies/dcp/assets/files/zip/data-tools/bytes/lion/nyclion_$LION.zip"
[ -d "$C/lion/$LION/lion/lion.gdb" ] || unzip -q -o "$ZIP" -d "$C/lion/$LION"
[ ! -e "$OUT" ] || mv "$OUT" "$OUT.old"
uv run -q --with duckdb --with pyogrio --with geopandas --with pyarrow python -I "$(dirname "$0")/build.py" \
  "$PAD" "$C/lion/$LION/lion/lion.gdb" "$(echo "$LION" | tr a-z A-Z)" "$OUT"
echo "$OUT"

#!/bin/sh
# Download the ready-made address file (about 52 MB) instead of building it:
#   addressfile/get.sh            -> ~/.cache/betanyc/address/nyc-addresses.sqlite
# It comes from this repo's newest GitHub release. To build it yourself instead: addressfile/make.sh
set -eu
OUT="${CACHE:-$HOME/.cache/betanyc}/address/nyc-addresses.sqlite"
URL="${URL:-https://github.com/BetaNYC/nyc-address-lookup/releases/latest/download/nyc-addresses.sqlite.gz}"
mkdir -p "$(dirname "$OUT")"
curl -fL "$URL" | gunzip > "$OUT.part"
[ ! -e "$OUT" ] || mv "$OUT" "$OUT.old"
mv "$OUT.part" "$OUT"
echo "$OUT"

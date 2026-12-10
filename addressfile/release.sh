#!/bin/sh
# Publish a built address file as a GitHub release, so people can use addressfile/get.sh.
# A person runs this, after checking the file (node addressfile/find_address.ts; node tests/referee.ts):
#   addressfile/release.sh [~/.cache/betanyc/address/nyc-addresses.sqlite]
set -eu
F="${1:-$HOME/.cache/betanyc/address/nyc-addresses.sqlite}"
meta() { sqlite3 "$F" "select value from meta where key = '$1'"; }
TAG="address-file-pad$(meta pad_release)-lion$(meta lion_release | tr A-Z a-z)"
GZ="$(mktemp -d)/nyc-addresses.sqlite.gz"  # get.sh downloads the asset by this name
gzip -9 -c "$F" > "$GZ"
gh release create "$TAG" "$GZ" -R BetaNYC/nyc-address-lookup --title "Address file: PAD $(meta pad_release), LION $(meta lion_release)" --notes "The address file for find_address, built $(meta built) from NYC Planning's PAD $(meta pad_release) and LION $(meta lion_release).

$(meta modified)

Download it with addressfile/get.sh, or build it yourself with addressfile/make.sh."

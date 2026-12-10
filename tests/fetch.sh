#!/bin/sh
# Pull the three test sources into data/ (git-ignored). Public open data, read-only, one request each.
set -eu
mkdir -p data
NY=https://data.ny.gov/resource/9s3h-dpkz.csv
NYC=https://data.cityofnewyork.us/resource
SINCE=${SINCE:-$(date -v-25d +%Y-%m-%d 2>/dev/null || date -d '25 days ago' +%Y-%m-%d)}

# NY State Liquor Authority licenses, five boroughs
curl -sfG "$NY" -o data/sla.csv \
  --data-urlencode '$select=licensepermitid,premisescounty,actualaddressofpremises,zipcode,georeference' \
  --data-urlencode "\$where=premisescounty in('New York','Kings','Queens','Bronx','Richmond')" \
  --data-urlencode '$limit=100000'

# 311 complaints, up to 10,000 of each location type
for t in ADDRESS INTERSECTION BLOCKFACE PLACENAME; do
  curl -sfG "$NYC/erm2-nwe9.csv" -o "data/311_$t.csv" \
    --data-urlencode '$select=unique_key,incident_address,street_name,cross_street_1,cross_street_2,intersection_street_1,intersection_street_2,borough,incident_zip,bbl,latitude,longitude' \
    --data-urlencode "\$where=address_type='$t' AND created_date >= '$SINCE'" \
    --data-urlencode '$order=unique_key' --data-urlencode '$limit=10000'
  sleep 2
done

# NYPD motor vehicle collisions
curl -sfG "$NYC/h9gi-nx95.csv" -o data/crashes.csv \
  --data-urlencode '$select=collision_id,borough,zip_code,latitude,longitude,on_street_name,cross_street_name,off_street_name' \
  --data-urlencode "\$where=crash_date >= '$SINCE'" --data-urlencode '$limit=20000'
wc -l data/*.csv

#!/usr/bin/env bash
# macOS / Linux equivalent of fetch-data.ps1. Downloads OSM + GTFS + OTP jar
# into otp/ (gitignored). OTP auto-detects the .pbf and GTFS .zip at build time.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OTP="$ROOT/otp"
mkdir -p "$OTP"

OSM="$OTP/washington-latest.osm.pbf"
if [ ! -f "$OSM" ]; then
  echo "Downloading Washington OSM extract (~340 MB)..."
  curl -L --fail -o "$OSM" "https://download.geofabrik.de/north-america/us/washington-latest.osm.pbf"
fi

echo "Downloading GTFS transit feeds..."
curl -L --fail -o "$OTP/king_county_metro.zip" "https://metro.kingcounty.gov/GTFS/google_transit.zip"
curl -L --fail -o "$OTP/sound_transit.zip" "https://www.soundtransit.org/GTFS-rail/40_gtfs.zip"

JAR="$OTP/otp-2.6.0-shaded.jar"
if [ ! -f "$JAR" ]; then
  echo "Downloading OpenTripPlanner 2.6 jar (~178 MB)..."
  curl -L --fail -o "$JAR" "https://repo1.maven.org/maven2/org/opentripplanner/otp/2.6.0/otp-2.6.0-shaded.jar"
fi

echo "Done. Next: build the graph:"
echo "  java -Xmx16g -jar otp/otp-2.6.0-shaded.jar --build --save otp"

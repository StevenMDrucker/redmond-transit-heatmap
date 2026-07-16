# Downloads everything the OTP graph build needs into otp/ (which is gitignored):
#   - Washington OpenStreetMap extract (~340 MB)
#   - King County Metro GTFS (regional: buses + ST Express + Seattle streetcar)
#   - Sound Transit GTFS (adds the 2 Line light rail to Redmond)
#   - OpenTripPlanner 2.6 shaded jar (~178 MB)
# OTP auto-detects the .pbf and GTFS .zip files placed in otp/ at build time.
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$otp = Join-Path $root "otp"
New-Item -ItemType Directory -Force -Path $otp | Out-Null

$osm = Join-Path $otp "washington-latest.osm.pbf"
if (-not (Test-Path $osm)) {
    Write-Output "Downloading Washington OSM extract (~340 MB)..."
    curl.exe -L --fail -o $osm "https://download.geofabrik.de/north-america/us/washington-latest.osm.pbf"
}
Write-Output "Downloading GTFS transit feeds..."
curl.exe -L --fail -o (Join-Path $otp "king_county_metro.zip") "https://metro.kingcounty.gov/GTFS/google_transit.zip"
curl.exe -L --fail -o (Join-Path $otp "sound_transit.zip") "https://www.soundtransit.org/GTFS-rail/40_gtfs.zip"

$jar = Join-Path $otp "otp-2.6.0-shaded.jar"
if (-not (Test-Path $jar)) {
    Write-Output "Downloading OpenTripPlanner 2.6 jar (~178 MB)..."
    curl.exe -L --fail -o $jar "https://repo1.maven.org/maven2/org/opentripplanner/otp/2.6.0/otp-2.6.0-shaded.jar"
}
Write-Output "Done. Next: scripts\build-graph.ps1  (builds otp\graph.obj, ~3 min)"

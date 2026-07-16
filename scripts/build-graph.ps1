# Builds the OTP graph from OSM + GTFS. One-time (re-run when data changes).
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
. (Join-Path $PSScriptRoot "find-java.ps1")
$jar = Join-Path $root "otp\otp-2.6.0-shaded.jar"
$otpDir = Join-Path $root "otp"
Write-Output "Building OTP graph (this can take several minutes)..."
& $Java "-Xmx16g" -jar $jar --build --save $otpDir
Write-Output "Build exit code: $LASTEXITCODE"

# Loads the prebuilt graph and starts the OTP server on http://localhost:8080
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
. (Join-Path $PSScriptRoot "find-java.ps1")
$jar = Join-Path $root "otp\otp-2.6.0-shaded.jar"
$otpDir = Join-Path $root "otp"
Write-Output "Starting OTP server on http://localhost:8080 ..."
& $Java "-Xmx8g" -jar $jar --load $otpDir

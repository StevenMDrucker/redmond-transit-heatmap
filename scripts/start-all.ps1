# Starts all three servers, each in its own PowerShell window:
#   1. OTP routing engine   -> http://localhost:8080
#   2. FastAPI backend       -> http://localhost:8799
#   3. Vite frontend         -> http://localhost:5174
# Run the OTP graph build first (scripts\build-graph.ps1) if otp\graph.obj is missing.
$scripts = $PSScriptRoot
$root = Split-Path $scripts -Parent

if (-not (Test-Path (Join-Path $root "otp\graph.obj"))) {
    Write-Warning "otp\graph.obj not found. Run scripts\build-graph.ps1 first."
    return
}

Start-Process powershell -ArgumentList "-NoExit","-File","`"$scripts\run-otp.ps1`""
Start-Sleep -Seconds 2
Start-Process powershell -ArgumentList "-NoExit","-File","`"$scripts\run-backend.ps1`""
Start-Process powershell -ArgumentList "-NoExit","-Command","cd `"$root\frontend`"; npm run dev"

Write-Output "Launched OTP (:8080), backend (:8799), frontend (:5174) in separate windows."
Write-Output "OTP takes ~30-60s to load the graph. Then open http://localhost:5174"

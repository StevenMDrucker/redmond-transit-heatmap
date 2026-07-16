# Locates java.exe from a Temurin/Adoptium install (PATH may be stale in-session).
# Dot-source this: . .\scripts\find-java.ps1 ; then use $Java
$Java = $null
$cmd = Get-Command java.exe -ErrorAction SilentlyContinue
if ($cmd) { $Java = $cmd.Source }
if (-not $Java) {
    $base = "C:\Program Files\Eclipse Adoptium"
    if (Test-Path $base) {
        $jdk = Get-ChildItem $base -Directory | Where-Object { $_.Name -like "jdk-21*" } | Select-Object -First 1
        if ($jdk) {
            $candidate = Join-Path $jdk.FullName "bin\java.exe"
            if (Test-Path $candidate) { $Java = $candidate }
        }
    }
}
if (-not $Java) { Write-Error "Java 21 not found. Install Temurin 21 first."; exit 1 }
Write-Output "Using Java: $Java"

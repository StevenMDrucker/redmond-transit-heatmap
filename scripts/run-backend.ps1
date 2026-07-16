# Starts the FastAPI backend on http://localhost:8799
$root = Split-Path $PSScriptRoot -Parent
$py = Join-Path $root "backend\.venv\Scripts\python.exe"
$appdir = Join-Path $root "backend"
& $py -m uvicorn main:app --app-dir $appdir --host 127.0.0.1 --port 8799 --reload

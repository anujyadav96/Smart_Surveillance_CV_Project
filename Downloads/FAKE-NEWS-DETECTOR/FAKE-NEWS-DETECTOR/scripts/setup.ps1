# One-time setup for Windows PowerShell. Run from the project root:  .\scripts\setup.ps1
$ErrorActionPreference = "Stop"

Write-Host "== Backend + ML (Python) ==" -ForegroundColor Cyan
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\pip.exe install -r backend\requirements.txt
.\venv\Scripts\pip.exe install matplotlib pytest httpx mongomock
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }

Write-Host "== Frontend (Node) ==" -ForegroundColor Cyan
Push-Location frontend
npm install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Pop-Location

Write-Host "Done. Next: edit backend\.env (MONGODB_URI, JWT_SECRET), put the dataset in ml_model\dataset and run train.py." -ForegroundColor Green

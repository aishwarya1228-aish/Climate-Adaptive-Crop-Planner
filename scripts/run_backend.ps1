# Local backend run helper (Windows PowerShell). Run from the repository root.
# Requires: pip install -r backend/requirements.txt
$env:DATABASE_URL = if ($env:DATABASE_URL) { $env:DATABASE_URL } else { "sqlite:///./agroclimate.db" }
$env:JWT_SECRET = if ($env:JWT_SECRET) { $env:JWT_SECRET } else { "dev-secret-change-me" }

Set-Location backend
python -m uvicorn app.main:app --reload --port 8000

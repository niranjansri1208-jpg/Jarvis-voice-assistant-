# J.A.R.V.I.S. PowerShell Launcher for Windows 11
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "[INFO] Creating virtual environment and installing dependencies..." -ForegroundColor Cyan
    python -m venv .venv
    & $venvPython -m pip install --upgrade pip
    & $venvPython -m pip install -r requirements.txt
}

Write-Host "Starting J.A.R.V.I.S. Neural Desktop Interface..." -ForegroundColor Cyan
& $venvPython (Join-Path $PSScriptRoot "main.py")

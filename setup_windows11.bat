@echo off
setlocal
title J.A.R.V.I.S. — Windows 11 Automated Setup
echo ============================================================
echo   J.A.R.V.I.S. AI VOICE ASSISTANT — WINDOWS 11 INSTALLER
echo ============================================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.10+ was not found in PATH.
    echo Please install Python 3.11 or 3.12 from https://www.python.org/downloads/
    echo IMPORTANT: Check "Add python.exe to PATH" during installation.
    pause
    exit /b 1
)

python --version
echo.
echo [1/3] Creating isolated virtual environment (.venv)...
if not exist ".venv" (
    python -m venv .venv
)

echo [2/3] Upgrading pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip

echo [3/3] Installing J.A.R.V.I.S. dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Dependency installation failed. Check your internet connection and retry.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   SETUP COMPLETE!
echo   Double-click launch_jarvis.bat to start J.A.R.V.I.S.
echo ============================================================
pause

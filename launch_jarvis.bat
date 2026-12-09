@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Virtual environment not found. Running setup_windows11.bat first...
    call setup_windows11.bat
)

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Setup did not complete. Please run setup_windows11.bat manually.
    pause
    exit /b 1
)

echo Launching J.A.R.V.I.S. Desktop Core...
".venv\Scripts\python.exe" main.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] J.A.R.V.I.S. exited with error code %errorlevel%.
    pause
)

@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\pythonw.exe" (
    echo [INFO] Virtual environment not found. Running setup_windows11.bat first...
    call setup_windows11.bat
)

set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT=%STARTUP%\JARVIS_AlwaysOn.lnk"
set "TARGET=%~dp0jarvis_background.vbs"

powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath = 'wscript.exe'; $s.Arguments = '\"%TARGET%\"'; $s.WorkingDirectory = '%~dp0'; $s.Description = 'J.A.R.V.I.S. Always-On Wake Word Listener'; $s.Save()"

echo.
echo ============================================================
echo   J.A.R.V.I.S. ALWAYS-ON AUTO-START ENABLED!
echo   - Starts silently in the Windows System Tray on boot.
echo   - Say "Hey Jarvis" anytime to pop the HUD open automatically.
echo ============================================================
echo Starting J.A.R.V.I.S. in the background now...
wscript.exe "%TARGET%"
pause

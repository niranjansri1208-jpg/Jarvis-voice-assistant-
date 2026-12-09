@echo off
setlocal
set "SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS_AlwaysOn.lnk"
if exist "%SHORTCUT%" (
    del /f /q "%SHORTCUT%"
    echo [OK] J.A.R.V.I.S. auto-start removed from Windows Startup.
) else (
    echo [INFO] J.A.R.V.I.S. auto-start was not enabled.
)
pause

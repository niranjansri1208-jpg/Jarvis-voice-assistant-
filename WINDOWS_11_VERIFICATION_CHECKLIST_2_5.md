# J.A.R.V.I.S. 2.5.8 — Windows 11 Live Verification Checklist

> **Current Status:** **NOT TESTED ON WINDOWS 11** (Automated code/security suite `199/199` passed on Linux Python `3.11.2` with `68/68` `.py` files compiled and `51/51` `.glb` checksums verified; all Windows 11 OS, PySide6 GPU/GUI, webcam, microphone, and Windows Credential Manager checks below MUST be executed on a live Windows 11 machine before final desktop sign-off.)

## Automated Harness Command (Run on Windows 11)
```powershell
.venv\Scripts\python.exe scripts\validate_windows_release.py
```
This script runs the full suite with `-W error::ResourceWarning` and writes `WINDOWS_11_LIVE_VALIDATION_RESULT.md`.

## Live Windows 11 Verification Matrix

| # | Verification Area | Command / Action on Windows 11 | Status |
|---|---|---|---|
| 1 | Complete Automated Test Suite (`199/199`) | `.venv\Scripts\python.exe -W error::ResourceWarning -m unittest discover -s tests` | **NOT TESTED** |
| 2 | PySide6 HUD & 3D PBR Armor Viewport Rendering | Launch `python main.py`; verify Iron Man HUD (`jarvis_hud_bg.jpg`), Hall of Armor 6 suits, and 3D directional shading render smoothly on the Qt UI thread | **NOT TESTED** |
| 3 | UI-Thread Safety (Signals & Dialogs) | Trigger Settings speech test, ConfirmationDialog approval, and Hologram swipe updates; confirm zero Qt cross-thread warnings | **NOT TESTED** |
| 4 | Webcam + MediaPipe Hand-Swipe Lifecycle | Enable webcam in Hologram Workshop; verify single open-palm left/right swipe scrolls suits (1.0s cooldown), then close dialog and verify camera LED turns off | **NOT TESTED** |
| 5 | Microphone + Clap / "Wake up Jarvis" Lifecycle | Verify `sounddevice` input stream opens cleanly, clap + `"wake up jarvis"` brings HUD to foreground, and stream closes cleanly on exit | **NOT TESTED** |
| 6 | Windows Credential Manager (`keyring`) | Store/read/delete API key via Settings; verify entry in Windows Credential Manager and zero plaintext secrets on disk | **NOT TESTED** |
| 7 | Windows NTFS Junction & `icacls` ACL Hardening | Executed automatically by `scripts\validate_windows_release.py` (`mklink /J` blocked, `icacls` applied) | **NOT TESTED** |
| 8 | Live Google OAuth & Shopping Checkout Redirect | Connect Google Workspace and test ShoppingAgent approval -> browser checkout -> `confirm order <id> <ref>` | **NOT TESTED** |
| 9 | Clean Application Shutdown | Quit J.A.R.V.I.S. from tray/window; confirm zero lingering `jarvis-*` threads or orphan `python.exe` processes in Task Manager | **NOT TESTED** |

> **[HISTORICAL ARCHIVE — Preserved for version lineage; superseded by J.A.R.V.I.S. 2.5.1 current reports (`TEST_REPORT_2_5.md`, `SECURITY_AUDIT_2_5.md`, `RELEASE_NOTES_2_5.md`, `WINDOWS_11_VERIFICATION_CHECKLIST_2_5.md`).]**

# J.A.R.V.I.S. 2.4 — Windows 11 Verification Checklist

**Automated Linux Build Status:** 135 / 135 PASSED (`-W error::ResourceWarning`), 51 / 51 `.glb` assets validated.  
**Windows 11 Live Hardware Status:** **NOT TESTED** — complete every check below on a real Windows 11 machine before final production sign-off.

## Live Windows 11 Checks
- [ ] **Installer & Dependencies:** Run `setup_windows11.bat` and verify `.venv` installs `PySide6`, `opencv-python`, `mediapipe`, `sounddevice`, `keyring`, and `google-auth-oauthlib` without errors.
- [ ] **Windows Test Suite & Live Harness:**
  ```bat
  .venv\Scripts\python.exe -W error::ResourceWarning -m unittest discover -s tests -v
  .venv\Scripts\python.exe scripts\validate_windows_release.py
  ```
- [ ] **Application Startup & Qt Rendering:** Launch `launch_jarvis.bat`; confirm original Iron Man HUD (`jarvis_hud_bg.jpg`), Mini Orb morph, and duplicate-dialog prevention work cleanly on High-DPI displays.
- [ ] **Holographic 3D Armor & Camera/MediaPipe:** Say *"holographic experience"* (or click **🦾 Armor**), scroll through Mark III–Mark 85, inspect parts, test keyboard/mouse controls, and click **✋ Start Hand Tracking** to verify live webcam + MediaPipe pinch/grab/snap/cancel and clean camera release on close.
- [ ] **Microphone & Audio Playback:** Test clap wake-up, *"Wake up Jarvis"*, STT recognition, Fish Audio / Edge / SAPI5 playback, and USB microphone disconnect recovery.
- [ ] **Credential Manager & Live Google OAuth:** Connect a test Google account, verify Windows Credential Manager storage (zero `google_token.json`), test Gmail/Calendar and Disconnect cleanup.
- [ ] **AI Provider Connections:** Test configured AI provider connection in **⚙ Settings -> Test Connection**.
- [ ] **Clean Application Shutdown:** Trigger **Quit Completely** from the system tray while pollers/dialogs are active and verify zero hangs or orphan processes in Task Manager.

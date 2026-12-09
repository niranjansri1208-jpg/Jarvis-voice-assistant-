# J.A.R.V.I.S. 2.5.8 — Release Candidate Checklist

**Version:** `2.5.8` (`jarvis.__version__`)  
**Release Status:** **RELEASE CANDIDATE — PENDING WINDOWS 11 LIVE HARDWARE SIGN-OFF**

## Completed & Verified (`PASSED` — 191 / 191 Automated Tests on Linux Python 3.11.2)
- [x] **Universal File Attachment System (`PASSED`):** Modular `jarvis/core/attachments/` processors (PDF, DOCX, TXT, MD, RTF, XLSX, CSV, conditional XLS, PNG/JPG/WEBP, 8 code languages), dark HUD paperclip & drag-and-drop bar, ZIP-bomb/macro/path-traversal guards, untrusted-input framing, conversation isolation, local Ollama privacy guard, and guaranteed temp cleanup (`tests/test_attachments_2_5_8.py`: `12 / 12`).
- [x] **Approval Authority Security (`PASSED`):** UI-thread-bound `TrustedHumanApprovalAuthority`, dialog-scoped `UIInteractionProof` (bare Booleans disabled), scope binding, short-lived single-use challenges, atomic token consumption (8-thread race verified), and optional out-of-process OS broker hook.
- [x] **Shopping Agent Data Integrity (`PASSED`):** Explicit `OrderStatus` lifecycle (`PENDING`, `CHECKOUT_OPENED`, `USER_CONFIRMED`, `CANCELLED`), unique checkout `snapshot_id`, snapshot-scoped cart deduction preserving post-checkout additions/quantities, repeated/concurrent confirmation & cancellation guards, order reference validation, and zero payment credential storage.
- [x] **Mission Execution Integrity & Security (`PASSED`):** `MissionState.VERIFICATION_FAILED`, mission `idempotency_key`, active subprocess termination on cancel, stale-callback protection, `is_safe_http_url()` untrusted URI blocking, and AST-verified zero `shell=True` / `eval()` / `exec()`.
- [x] **Filesystem, Archive & SQLite Hygiene (`PASSED`):** `SecureFilesystemGuard`, `validate_and_extract_archive()` (Zip-Slip/Tar-Slip protection), atomic SHA-256 writes, and zero SQLite `ResourceWarning`s (`contextlib.closing`).
- [x] **OAuth & Secret Redaction (`PASSED`):** Least-privilege scopes, `RLock` concurrent refresh, full disconnect cleanup, and `sanitize_secret_text()` across logs, errors, and mission history.
- [x] **Holographic 3D Armor & Hand-Swipe Scrolling (`PASSED`):** 51/51 binary glTF 2.0 PBR (`.glb`) assets SHA-256 validated with per-vertex `NORMAL` vectors, pure 3D directional-lit viewport, 6-suit Hall of Armor, open-palm `SWIPE_RIGHT`/`SWIPE_LEFT` suit scrolling with 1.0s cooldown and `mirror_swipe`.
- [x] **Video Editing & Pro Album Studio (`PASSED`):** Premiere Pro auto-apply, CapCut search-and-drag, render directory isolation, invalid action & closed-app handling, Photoshop `charIDToTypeID` ExtendScript fix, and Pro 300 DPI Layered Album Studio.
- [x] **Full Regression Suite & Test Isolation (`PASSED`):** **191 / 191 PASSED** (`python3 -W error::ResourceWarning -m unittest discover -s tests`), `63 / 63` `.py` files compiled cleanly, 0 failed, 0 errors, 0 `ResourceWarning`s, isolated temporary `snapshot_dir` in `TestVisionAndAutonomousOperation`.

## Pending Live Windows 11 Execution (`NOT TESTED` — Required Before Production Sign-Off)
- [ ] **Windows 11 Setup & Validation Harness:** Run `setup_windows11.bat` and `.venv\Scripts\python.exe scripts\validate_windows_release.py` on Windows 11 to generate `WINDOWS_11_LIVE_VALIDATION_RESULT.md`.
- [ ] **Live PySide6 GUI & 3D Armor Rendering:** Launch `launch_jarvis.bat`, verify Iron Man HUD, duplicate-dialog prevention, and 51-GLB Holographic Armor viewport.
- [ ] **Live Webcam & MediaPipe Hand-Swipe / Pinch Assembly:** Verify physical webcam tracking, open-palm suit swipes, pinch/grab/snap, and clean camera release on close.
- [ ] **Live Microphone & Voice Pipeline:** Verify clap wake-up, *"Wake up Jarvis"*, STT, TTS playback, and USB microphone disconnect recovery.
- [ ] **Live Google OAuth (Test Account):** Verify browser consent flow, Windows Credential Manager storage, Gmail/Calendar operations, and Disconnect cleanup.
- [ ] **Live Clean Shutdown:** Trigger **Quit Completely** from the system tray and confirm zero hangs or orphan processes.

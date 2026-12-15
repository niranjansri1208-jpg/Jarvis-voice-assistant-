# J.A.R.V.I.S. 2.6.0 — Release Candidate Checklist

**Version:** `2.6.0` (`jarvis.__version__`)  
**Release Status:** **RELEASE CANDIDATE — PENDING LIVE WINDOWS 10/11 HARDWARE & LIVE AI PROVIDER SIGN-OFF**

## Completed & Verified (`PASSED` — 222 / 222 Automated Tests on Linux Python 3.11.2)
- [x] **Cinematic Armor Engine 2.6.0 (`PASSED`):** Modern OpenGL 3.3 Core GLSL Cook-Torrance PBR shader pipeline (zero legacy `glBegin`/`glEnd`), VAO/VBO/EBO, FBO directional shadow pass, studio IBL reflections, ACES tone mapping, `51 / 51` high-detail anatomical `.glb` PBR textured assets (`7,740` triangles, `102` embedded PNG textures), smooth staggered assembly, nanotech morph wave, accurate backend reporting, and automatic `CPU_QPAINTER_FALLBACK` (`tests/test_cinematic_armor_2_6.py`: `4/4`, `tests/test_gpu_renderer_integration.py`: `5/5`).
- [x] **Stark Holographic Suit Lab & Armory Marketplace (`PASSED`):** 7 distinct built-in suits, 34-item `.glb` Stark Armory Store, Custom Suit Workshop (create/save/load/duplicate/customize), per-object Hybrid Hand + Mouse interaction, floating panel drag/resize, and camera-disconnect fallback (`tests/test_stark_suit_lab.py`: `4/4`, `tests/test_final_interaction_engine.py`: `6/6`, `tests/test_armory_store_and_real_suits.py`: `3/3`).
- [x] **Live Visual File Editor & 112×112 Circle Mode (`PASSED`):** Natural-language open-and-edit commands for `.docx` and text/code files (including OneDrive folders), live visual editing dialog, `112×112` glowing Circle Orb mode, safe `python-docx` in-place replacement preserving formatting, and `.bak` backup creation (`tests/test_live_file_editor_and_circle_mode.py`: `4/4`).
- [x] **Universal File Attachment System (`PASSED`):** PDF, DOCX, TXT, MD, RTF, XLSX, CSV, conditional XLS, PNG/JPG/WEBP, 8 code languages, ZIP-bomb/macro/path-traversal guards, untrusted-input framing, conversation isolation, local Ollama privacy guard, and guaranteed temp cleanup (`tests/test_attachments_2_5_8.py`: `12/12`).
- [x] **Consolidated 2.6.0 Security Audit (`PASSED`):** Zero `shell=True`, zero raw `eval()`/`exec()`, zero `pickle`/unsafe YAML, zero hardcoded API keys, UI-thread-bound `TrustedHumanApprovalAuthority`, `SecureFilesystemGuard`, Zip-Slip/Tar-Slip protection, `is_safe_http_url()`, snapshot-bound `ShoppingAgent`, and secret redaction. See `SECURITY_AUDIT_2_6_0.md`.
- [x] **Release Documentation Updated to 2.6.0 (`PASSED`):** Updated `README.md`, `RELEASE_NOTES_2_6_0.md`, `SECURITY_AUDIT_2_6_0.md`, `TEST_REPORT_2_6.md`, `WINDOWS_11_VERIFICATION_CHECKLIST_2_6.md`, and `RELEASE_CHECKLIST.md`.
- [x] **Full Regression Suite & Compilation (`PASSED`):** **222 / 222 PASSED** (`python3 -W error::ResourceWarning -W error::SyntaxWarning -m unittest discover -s tests`), `72 / 72` `.py` files compiled cleanly, `0` failed, `0` errors, `0` warnings.

## Pending Live Windows 10/11 & Provider Execution (`NOT TESTED` — Required Before Final Sign-Off)
- [ ] **Windows 10/11 Installation & Compatibility:** Run `setup_windows11.bat` and `.venv\Scripts\python.exe scripts\validate_windows_release.py` on Windows 10/11.
- [ ] **Actual Windows Desktop Startup & Clean Shutdown:** Launch `launch_jarvis.bat`, verify Stark HUD, and confirm **Quit Completely** exits with zero orphan `python.exe` processes.
- [ ] **Physical GPU OpenGL 3.3 GLSL PBR Rendering:** Verify live `GPU_OPENGL_33_GLSL_PBR` shader compilation, FBO shadow pass, and real `GL_RENDERER` / `GL_VERSION` on physical GPU hardware.
- [ ] **Physical Webcam & MediaPipe Hand Tracking:** Verify live landmarks, open-palm suit swipes, pinch-drag, and clean camera release on close.
- [ ] **Physical Microphone & Voice Lifecycle:** Verify `sounddevice` input stream, clap + *"Wake up Jarvis"*, TTS playback, and clean stream shutdown.
- [ ] **Windows Credential Manager (`WinVaultKeyring`):** Verify live OS vault storage/retrieval/deletion and NTFS ACL hardening.
- [ ] **Live AI Providers:** Verify live API connectivity and configured models (`scripts\validate_windows_release.py --check-providers`).

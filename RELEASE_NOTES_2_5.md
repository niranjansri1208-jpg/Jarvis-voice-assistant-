# J.A.R.V.I.S. 2.5.8 — Release Notes

## [2.5.8] — Universal File Attachment System
- **Chat HUD Attachment Interface (`jarvis/ui/attachment_bar.py`, `jarvis/ui/main_window.py`):** Added modern paperclip (`📎`) button beside chat input, multi-file picker, drag-and-drop file attachment, futuristic dark HUD preview cards (filename, size, type badge, remove `✕`, progress bar, error + retry `↻`, clear all), and local vs. cloud privacy indicator.
- **Modular Attachment Engine (`jarvis/core/attachments/`):** Implemented `file_validator.py`, `document_processor.py`, `spreadsheet_processor.py`, `image_processor.py`, `attachment_context.py`, and lazy-executor `attachment_manager.py`.
- **Supported Formats:** Documents (PDF, DOCX, TXT, Markdown, RTF), Spreadsheets (XLSX, CSV, conditional XLS via `xlrd`), Images (PNG, JPG/JPEG, WEBP with EXIF stripping), and Programming files (PY, JS, TS, HTML, CSS, JSON, XML, SQL).
- **Multi-Provider AI & Privacy Integration (`jarvis/core/ai_brain.py`, `jarvis/core/command_router.py`):** Full support across OpenAI, Anthropic, Gemini, OpenRouter, Groq, DeepSeek, NVIDIA, Ollama, and Custom providers with vision payloads where supported, extracted-text fallback, and strict local-only Ollama privacy (`allow_cloud_fallback=False`).
- **Security Hardening & Regression Verification:** Extension/MIME/magic-byte validation, path traversal & symlink blocking, ZIP-bomb & VBA macro detection, zero code/macro execution, untrusted-input prompt delimiters, conversation-scoped isolation, and guaranteed temp file cleanup. Verified **199 / 199 PASSED** (`-W error::ResourceWarning -W error::SyntaxWarning`), `67 / 67` Python files compiled, `51 / 51` GLB checksums verified. Live Windows 11 checks remain `NOT TESTED`.

## [2.5.7] — Windows Validation Accuracy
- **Strict WinVaultKeyring Verification (`scripts/validate_windows_release.py`):** Explicitly requires `WinVaultKeyring` (rejecting arbitrary/plaintext/fake backends with `FAILED`), tests set/get/delete, guarantees `delete_password` cleanup in `finally:` even on failure, and verifies post-delete removal.
- **Accurate `PASSED` / `FAILED` / `NOT TESTED` Classification:** Distinguishes missing hardware/packages (`NOT TESTED`) from runtime failures when hardware/components exist (`FAILED`) across NTFS junctions, `icacls`, microphone `InputStream`, webcam frame capture + MediaPipe `solutions`, and PySide6 GUI startup/shutdown.
- **Windows 10 vs. Windows 11 Detection:** Separately detects Windows 10 (build `< 22000`, writes `WINDOWS_10_VALIDATION_RESULT.md`, never eligible for Windows 11 sign-off) and Windows 11 (build `>= 22000`, writes `WINDOWS_11_LIVE_VALIDATION_RESULT.md`), recording exact OS version and Python version.
- **Mocked Windows Validation Regression Suite (`tests/test_windows_validation_2_5_7.py`):** Added 10 automated tests (`168 / 168 PASSED`, `50 / 50` Python files compiled with `-W error::SyntaxWarning`, `51 / 51` GLB checksums verified, restricted-HOME passing). Live Windows 11 hardware checks remain `NOT TESTED`.

## [2.5.6] — Final Regression Test Corrections
- **Deterministic Offline Isolation Tests (`tests/test_jarvis_2_5_1.py`):** Mocked `AIBrain.generate_reply()` deterministically in `test_12` and `test_13` so zero external AI providers, API keys, Ollama, or internet access are required; verified `SecureFilesystemGuard.validate_path()` raises `FilesystemSecurityError` on traversal outside `allowed_roots`; registered `self.addCleanup(self._tmp.cleanup)` so temporary directories clean up reliably even on failure.
- **Expanded Restricted-HOME Coverage (`test_13_restricted_home_nonexistent_inaccessible_and_explicit_dirs`):** Deterministically verified fresh writable `HOME`, nonexistent `HOME`, inaccessible read-only `HOME` (`chmod 0o555` on POSIX), explicit `JARVIS_DATA_DIR`, explicit `workspace_dir`, and explicit `creations_root` with zero unexpected writes to `HOME`.
- **Reconciled Verification:** **158 / 158 PASSED** (`-W error::ResourceWarning -W error::SyntaxWarning`), `49 / 49` Python files compiled, `51 / 51` `.glb` checksums verified. Live Windows 11 checks remain `NOT TESTED`.

## [2.5.5] — Final Isolation Corrections
- **Configurable Creation Directory & Lazy Initialization (`jarvis/core/code_builder.py`, `jarvis/core/command_router.py`, `jarvis/core/vision_agent.py`):** Added `JARVIS_CREATIONS_DIR` support and lazy `_ensure_creations_root()` creation in `AutonomousCodeBuilder` (zero filesystem writes during construction), added `workspace_dir` parameter to `CommandRouter` propagating isolated paths to all sub-agents while preserving default Windows Desktop `Jarvis_Creations` behavior and active `SecureFilesystemGuard` protections.
- **SyntaxWarning Fix (`scripts/validate_windows_release.py`):** Converted the module docstring to a raw string (`r"""..."""`) eliminating the invalid escape sequence warning in the Windows `.venv\Scripts\python.exe` command example.
- **3-Mode Isolation Verification (`tests/test_jarvis_2_5_1.py`):** Added `test_12_explicit_workspace_and_builder_never_write_to_home` and verified **157 / 157 PASSED** (`-W error::ResourceWarning -W error::SyntaxWarning`) under writable isolated `HOME`, nonexistent/inaccessible `HOME`, and isolated `JARVIS_DATA_DIR`. Live Windows 11 checks remain `NOT TESTED`.

## [2.5.4] — Documentation & Final Release Validation Pass
- **Security Audit Reconciliation (`SECURITY_AUDIT_2_5.md`):** Corrected stale `152` count to reconciled `156` automated unit/security tests with full per-module breakdown while preserving the actual Linux `6.12.105+` (`x86_64`), Python `3.11.2` execution environment.
- **Windows Validation Harness Hardening (`scripts/validate_windows_release.py`):** Strictly gated all Windows-specific checks (NTFS junctions, `icacls` ACL verification, Windows Credential Manager `keyring` backend, live microphone, live webcam/MediaPipe, and PySide6 GUI shutdown) on `os.name == "nt"` and actual backend/ACL verification so platform-specific checks can never be falsely marked `PASSED`; writes `WINDOWS_11_LIVE_VALIDATION_RESULT.md` only on Windows.
- **Home-Directory Isolation Proof:** Verified all `156 / 156` tests pass with `HOME=/nonexistent_readonly_home` and `-W error::ResourceWarning`.

## [2.5.3] — Final Regression Corrections
- **Test Isolation (`tests/test_jarvis.py`):** Assigned a temporary writable `snapshot_dir` (`root / "vision_snapshots"`) to `router.vision` inside `TestVisionAndAutonomousOperation.setUp()`, automatically cleaned up in `tearDown()`, eliminating any dependency on user home-directory permissions.
- **Documentation Reconciliation:** Updated `RELEASE_CHECKLIST.md` (eliminating stale `135 / 135` count) and reconciled all active 2.5 reports (`README.md`, `TEST_REPORT_2_5.md`, `SECURITY_AUDIT_2_5.md`, `WINDOWS_11_VERIFICATION_CHECKLIST_2_5.md`) to `2.5.3` and **156 / 156 PASSED** while preserving all 15 historical reports with `[HISTORICAL ARCHIVE]` labels and keeping live Windows 11 checks honestly marked `NOT TESTED`.

## [2.5.2] — Bug Fix & Release Validation
- **Confirmed Test Fix (`tests/test_jarvis_2_5_1.py`):** Fixed `VideoEditingSuite` test constructor call to use the actual `render_dir=self.tmp_dir / "vid"` parameter and verified automatic render directory creation.
- **Video Editing Regression Coverage (`tests/test_jarvis_2_5_1.py`):** Added full regression coverage for Premiere Pro effect auto-application, CapCut effect/transition search-and-drag, render directory creation, invalid editor actions (`Unsupported action`), and closed/missing external application handling (`NOT_RUNNING`).
- **Shopping Agent & Security Verification:** Confirmed all 7 shopping cart integrity checks (checkout snapshots, post-checkout new products, extra quantities of existing products, repeated confirmation, 8-thread concurrent confirmation, cancellation, and order reference validation) plus untrusted URL blocking and subprocess cleanup.
- **Documentation & Verification Reconciliation:** Reconciled all current reports (`README.md`, `TEST_REPORT_2_5.md`, `SECURITY_AUDIT_2_5.md`, `RELEASE_CHECKLIST.md`, `WINDOWS_11_VERIFICATION_CHECKLIST_2_5.md`) to `2.5.2` and **156 / 156 PASSED** (`-W error::ResourceWarning`), `49 / 49` Python files compiled, `51 / 51` `.glb` checksums verified, while keeping all live Windows 11 checks honestly marked `NOT TESTED` until executed on Windows 11.

## [2.5.1] — Final Correction Pass
- **Shopping Cart Data Integrity (`jarvis/core/shopping_agent.py`):**
  - Bound every checkout order to a unique `snapshot_id` (`SNAP-XXXX-...`) in `OrderRecord` and `pending_action`.
  - Fixed `confirm_order_completed()` and `cancel_order(..., clear_cart=True)` to remove **only** the confirmed/cancelled order snapshot quantities from the current cart — products or additional quantities added while checkout is open are preserved intact.
  - Added atomic guard rejecting repeated cancellation of already-`CANCELLED` orders alongside repeated confirmation rejection.
- **Security & Integrity Regression Tests (`tests/test_jarvis_2_5_1.py`):**
  - Added 7 targeted regression tests covering post-checkout product additions, post-checkout quantity additions, repeated confirmation/cancellation rejection, 8-thread concurrent order confirmation race, cart mutation during checkout, approval token replay, untrusted URL blocking, mission cancellation subprocess cleanup, and 51-GLB SHA-256 verification.
- **Documentation Reconciliation:**
  - Corrected `README.md` Release 2.5.0 Verification from `135/135` to `145/145`, added Release 2.5.1 Verification (`152/152`), reconciled `TEST_REPORT_2_5.md`, `SECURITY_AUDIT_2_5.md`, `RELEASE_CHECKLIST.md`, and `WINDOWS_11_VERIFICATION_CHECKLIST_2_5.md`, and labeled all 15 historical pre-2.5 reports as `[HISTORICAL ARCHIVE]` while preserving their original contents.

## [2.5.0] — Production Hardening Baseline (145/145 Automated Tests)
- Added explicit `OrderStatus` tracking (`PENDING`, `CHECKOUT_OPENED`, `USER_CONFIRMED`, `CANCELLED`), cart preservation during open checkout, and `CommandRouter` order lifecycle commands.
- Added `is_safe_http_url()` and hardened `ComputerController.open_website()` against non-HTTP URI schemes.
- Regenerated all 51 `.glb` assets with glTF 2.0 per-vertex `NORMAL` vectors and PBR `pbrMetallicRoughness` materials + upgraded `Armor3DViewportWidget` with directional Lambertian & metallic rim shading.

---

### Stark Armory Store, New Interactive Buttons & Real Suits 3D Mode
- **Real Suits 3D Metallic Renderer (`jarvis/core/armor_assembly.py`, `jarvis/ui/hologram_experience.py`)**:
  - Defaults the 3D Suit Lab viewport to **Real Suit Mode (`🛡️ Real Suit`)** with opaque multi-zone metallic armor paint (primary crimson/steel plates, gold-titanium faceplate/biceps/thighs/abdomen, dark titanium joints, crisp panel seams, high-gloss Blinn-Phong metallic specular highlights, and glowing Arc Reactor, eyes, and repulsors) tailored to all 7 suits (`MARK I`, `MARK III`, `MARK VII`, `MARK XLII`, `MARK XLIV`, `MARK L`, `MARK LXXXV`).
  - One-click toggle between **`🛡️ Real Suit`** and **`🔷 Hologram`** projection mode.
- **Stark Armory Store (`jarvis/core/armory_store.py`, 9th Floating Panel `armory_store`)**:
  - 18 iconic Iron Man items across **Weapons (9)**, **Defense (4)**, **Propulsion (3)**, and **Tactical (2)** with Stark Credits (`25,000 CR`, 4 starter items unlocked).
  - **Grab & Use Workflow**: Click **`✋ Grab to 3D`** to spawn any item as a glowing 3D holo-module in the workshop, then **grab and drag it onto the suit with Mouse Left-Drag OR Hand Pinch** to snap & equip it, or use **`⚡ Equip`**, **`🔥 Use / Fire`**, **`✕ Unequip`**, and top-bar **`🔥 Use Equipped`** to trigger live 3D weapon, shield, blade, missile, lightning, flame, and thruster FX.

### Custom Suit Workshop & 34-Item GLB Marketplace
- **Dedicated Create New Suit, Duplicate & Customize Buttons (`jarvis/core/suit_workshop.py`)**: Create, save, load, duplicate, and customize Iron Man suits (`custom_suits.json` persistence, custom metallic colors, proportions, power cores, and saved loadouts).
- **34-Item Armor-Piece Marketplace with Real 3D GLB Previews (`jarvis/core/armory_store.py`, `jarvis/ui/gpu_viewport.py`)**: 34 individual armor plates, weapons, shields, propulsion units, and tactical upgrades — every item mapped to a real `.glb` file with a live rotating 3D GLB preview (`GlbPreview3DWidget`), Hand Pinch & Mouse Drag pickup, and automatic attachment to the exact body position.
- **GPU-Accelerated OpenGL Renderer & Smooth Hologram-to-Solid Morph (`jarvis/ui/gpu_viewport.py`, `jarvis/ui/hologram_experience.py`)**: Hardware `QOpenGLWidget` + `PyOpenGL` metallic Blinn-Phong renderer with automatic `QPainter` fallback and smooth `solid_morph` (`0.0` ↔ `1.0`) hologram-to-solid-armor transformation.

### GPU OpenGL Renderer Integration Fix (`jarvis/ui/gpu_viewport.py`, `jarvis/ui/hologram_experience.py`)
- **Mounted Hardware OpenGL Viewport (`GpuOpenGLArmorCanvas`):** Mounted directly inside `Armor3DViewportWidget` and `GlbPreview3DWidget` with `WA_TransparentForMouseEvents`, depth buffering (`GL_DEPTH_TEST`/`GL_LEQUAL`), perspective projection (`gluPerspective`/`glFrustum`), 3-point metallic studio lighting (`GL_LIGHT0/1/2`), and metallic Blinn-Phong `GL_SPECULAR`/`GL_SHININESS`/`GL_EMISSION` shading across all **51 `.glb` armor assets** and **34 `.glb` store items**.
- **Smooth Hologram-to-Solid Morph & Camera Controls:** Connected `solid_morph` (`0.0` ↔ `1.0`) and camera orbit/pan/zoom directly to OpenGL material/depth/transform state, skipping CPU polygon rasterization when GPU rendering is active while preserving `_projected_centers` and Hybrid Hand + Mouse interaction.
- **Automatic CPU Fallback & Honest Runtime Reporting:** `renderer_backend` reports `GPU_OPENGL_ACTIVE` **only** after `initializeGL()` succeeds and `paintGL()` completes a real frame; any init or runtime OpenGL failure automatically falls back to `CPU_QPAINTER_FALLBACK`. Verified **199 / 199 PASSED** (`194` existing + `5` new GPU renderer integration tests using deterministic `_MockGL`), `68 / 68` Python files compiled, `51 / 51` `.glb` checksums verified. Live Windows 11 hardware GPU verification remains `NOT TESTED` until executed on Windows 11.

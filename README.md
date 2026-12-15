# J.A.R.V.I.S. 2.6.0 — Cinematic Armor Engine & Autonomous AI Desktop Assistant (Windows 10/11)

J.A.R.V.I.S. is a modular Python + PySide6 desktop AI assistant featuring a live Iron Man Stark HUD, multi-provider AI brain (13 cloud + local providers), Fish Audio / Edge / OpenAI / Gemini / SAPI5 voice engine, Computer Vision, Photoshop & video editing automation, Google Workspace integration, and a security-hardened **2.2 Autonomous Execution Pipeline**.

---

## Architecture Overview

Every autonomous and visual action follows one enforced execution pipeline:

```text
USER GOAL -> AI PLANNING -> ACTION SCHEMA VALIDATION -> MISSION CHECK
  -> PERMISSION CHECK -> EXPLICIT USER APPROVAL (IF HIGH RISK)
  -> EXECUTION -> INDEPENDENT VERIFICATION -> HONEST RESULT REPORT & AUDIT LOG
```

### Core Modules
- `jarvis/core/mission_manager.py`: Centralized `MissionManager` with unique `MSN-*` IDs, 10-state machine (`IDLE` → `PLANNING` → `VALIDATING` → `AWAITING_APPROVAL` → `EXECUTING` → `VERIFYING` → `COMPLETED` / `FAILED` / `CANCELLED` / `TIMED_OUT`), single active mission per agent, independent `CancellationToken`s, timeout/max-step enforcement, pause/resume, and shutdown cleanup.
- `jarvis/core/permission_manager.py`: Deterministic `LOW` / `MEDIUM` / `HIGH` risk classification, default-deny for unknown actions, single-use expiring approvals scoped to `(mission_id, action_id, action_type, args_hash)`, and rejection of AI/screen self-approval.
- `jarvis/core/verification_engine.py`: Independent verification against SQLite records, filesystem readability, and provider receipts. Distinguishes `SUCCESS_VERIFIED`, `SUCCESS_UNVERIFIED`, `FAILED`, `CANCELLED`, `TIMED_OUT`, `REQUIRES_APPROVAL`, and `PARTIALLY_COMPLETED`.
- `jarvis/core/autonomous_agent.py`: Strict JSON schema validator (`ACTION_SCHEMAS`), unified action runner, and visual Observe → Propose → Approve → Act → Verify loop with no silent GUI auto-approval.
- `jarvis/core/vision_agent.py`: High-DPI screen capture, webcam capture, multimodal OCR, UI element grounding, untrusted-screen prompt-injection framing, and automatic expired screenshot cleanup.
- `jarvis/core/ai_brain.py`: 13 AI providers (**Google Gemini, OpenAI, Anthropic, Groq, OpenRouter, DeepSeek, Mistral, NVIDIA NIM, Meta Llama, Experiential Labs, AgentRouter, Ollama, Custom**).
- `jarvis/core/tts_providers.py` & `jarvis/core/voice_engine.py`: Multi-provider TTS (**Fish Audio, Edge TTS, OpenAI TTS, Gemini TTS, offline SAPI5**), sequential playback queue, barge-in, and acoustic **Clap + "Wake up Jarvis"** detection.
- `jarvis/core/computer_control.py`, `photoshop_studio.py`, `video_editor.py`, `code_builder.py`, `ppt_designer.py`, `doc_designer.py`, `google_workspace.py`, `transport_engine.py`, `media_shopping.py`, `security.py`.

---

## Features & API Key Requirements

| Feature | API Key / Setup Required |
|---|---|
| Local Voice (SAPI5), Calculator, Notes, Tasks, Reminders, Local Music, Safe File Search, Transport Estimates | None (works offline / locally) |
| AI Chat, Code/Website/App Clone, PowerPoint/Word Generation, Screen/Camera Vision | Any 1 configured AI provider key (or free local **Ollama**) |
| Fish Audio Expressive Voice | `FISH_API_KEY` (or **Settings → Voice Engine**) — see `FISH_AUDIO_SETUP.md` |
| Gmail & Google Calendar | Google Cloud OAuth `credentials.json` + OS Keyring (`keyring`) |
| Photoshop Album Sheet Studio (PSD Auto-Clip) | Local Adobe Photoshop installation (or Pillow Instant Spread without Photoshop) |

---

## Local Ollama Setup (No Cloud API Key Required)

1. Install [Ollama for Windows](https://ollama.com/download/windows).
2. Pull a chat model (and optional vision model):
   ```bat
   ollama pull llama3.2
   ollama pull llama3.2-vision
   ```
3. In J.A.R.V.I.S. **⚙ SETTINGS → 🧠 AI Brain & General**, select **Ollama (Local)** (Base URL `http://localhost:11434`). Local providers never fail over to cloud APIs unless you explicitly enable **Cloud Failover**.

---

## Windows 10 / 11 Installation & Execution

1. Install **Python 3.11+** (64-bit) with *"Add Python to PATH"* checked.
2. Extract `jarvis_ai_assistant.zip` to a folder (e.g. `C:\JARVIS\jarvis_assistant`).
3. Run `setup_windows11.bat` once to create `.venv` and install all dependencies from `requirements.txt`.
4. Launch J.A.R.V.I.S. via `launch_jarvis.bat` (or `enable_autostart.bat` for Windows startup).

---

## Security & Privacy Notes

- **Local Storage**: SQLite memory (`jarvis.db`), `settings.json` (excluding all API keys), and temporary vision snapshots live inside `%LOCALAPPDATA%\JARVIS_Assistant` (restricted permissions `0o700` where supported).
- **Secrets**: API keys and Google OAuth tokens are stored in Windows Credential Manager (`keyring`) or private in-memory session storage—never written to `settings.json`, never exported to `os.environ`, never silently written as plaintext tokens on disk, and redacted from logs and speech output.
- **Retention & Cleanup**: Configurable `screenshot_retention_hours` (default `24h`) auto-deletes expired snapshots; `conversation_retention_days` (default `30d`), `purge_old_conversations()`, `clear_all_user_data()`, and `GoogleWorkspaceClient.disconnect()` provide explicit cleanup.
- **External Data**: Only sent to the AI, TTS, weather, or Google Workspace provider you explicitly configure and invoke.

---

## Running Automated Tests

```bat
.venv\Scripts\python.exe -W error::ResourceWarning -m unittest discover -s tests -v
```

---

## Known Limitations & Troubleshooting

- **GUI Verification**: External Windows GUI clicks/typing cannot always be independently confirmed via OS accessibility trees; `VerificationEngine` honestly reports them as `SUCCESS_UNVERIFIED` rather than `SUCCESS_VERIFIED`.
- **Manual Windows Testing Required**: Live microphone capture (`sounddevice`), acoustic clap detection, `winmm.dll` MCI audio playback, live Windows GUI automation (`pyautogui` / Win32), and Adobe Photoshop / Premiere / CapCut desktop hooks must be verified on a real Windows 10/11 desktop.
- **503 / 429 Cloud Spikes**: Keep **Model Switcher** set to **Auto** in Settings so J.A.R.V.I.S. automatically retries and switches across available models.

## Stark Holographic 3D Armor Assembly System (v2.3)

J.A.R.V.I.S. includes a complete modular 3D holographic armor assembly workshop integrated directly into the Stark HUD (`jarvis/ui/hologram_experience.py`, `jarvis/core/armor_assembly.py`, `jarvis/core/hand_tracking.py`):

- **51 Modular Armor Components (real binary glTF 2.0 .glb assets)** across **HEAD** (6), **TORSO** (6), **ARMS** (10), **HANDS** (14, including all 5 articulated fingers per hand & repulsors), and **LOWER BODY** (14).
- **Real 3D Rendering & glTF 2.0 (`.glb`/`.gltf`) Support:** Loads custom `.glb` models from `jarvis/assets/armor_models/` (see `manifest.json`) and falls back cleanly to labeled procedural 3D polyhedral geometry when custom assets are not supplied.
- **MediaPipe Hand-Tracking Interaction:** Open palm activates interaction, open-palm swipe right/left scrolls Hall of Armor suits (next/previous suit with 1s cooldown when no part is selected), thumb-index pinch grabs and moves floating components, releasing pinch triggers Smart Snap-to-Assembly validation, fist cancels selection, two hands orbit/zoom, and losing hand visibility safely pauses tracking. Mouse orbit/zoom/click fallback is always available.
- **6 Workshop Modes:** Mode A (Hologram Workshop), Mode B (Manual Assembly), Mode C (Exploded View), Mode D (Automatic Cinematic Assembly), Mode E (Component Inspection), and Mode F (Completed Armor Presentation).
- **Voice Commands (via existing J.A.R.V.I.S. Voice Engine):** *"open armor assembly"*, *"show the helmet"*, *"show the arc reactor"*, *"assemble the left arm"*, *"activate exploded view"*, *"rotate the armor"*, *"reset assembly"*, and *"complete the armor"*.

### Release 2.5.0 Verification
- Automated test suite (2.5.0 baseline): **145 / 145 PASSED** (`python3 -W error::ResourceWarning -m unittest discover -s tests -v`).
- See `SECURITY_AUDIT_2_5.md`, `TEST_REPORT_2_5.md`, `RELEASE_NOTES_2_5.md`, and `WINDOWS_11_VERIFICATION_CHECKLIST_2_5.md`.

### Release 2.5.7 Final Correction Pass (Historical Baseline)
- **Shopping Cart Data Integrity:** Checkout orders are bound to a unique `snapshot_id` (`SNAP-XXXX-...`). `confirm_order_completed()` and `cancel_order(..., clear_cart=True)` remove **only** the confirmed/cancelled order snapshot quantities from the current cart — products or additional quantities added after the checkout snapshot was created are always preserved. Repeated confirmation and repeated cancellation are rejected atomically under lock.
- **Security & Concurrency Regression Coverage:** Verified concurrent order confirmation (8-thread race), cart mutation during checkout, approval token replay rejection, untrusted URL blocking (`javascript:`, `file://`, `data:`, `vbscript:`), mission subprocess cleanup, zero `shell=True` / `eval()` / `exec()`, and all 51 PBR `.glb` SHA-256 checksums.
- **Verified Test Count (2.5.7):** **199 / 199 PASSED** (`python3 -W error::ResourceWarning -m unittest discover -s tests`), `68 / 68` Python files compiled cleanly (`py_compile`), `51 / 51` `.glb` checksums verified. Live Windows 11 hardware/GUI checks remain **NOT TESTED** until executed on Windows 11 via `scripts/validate_windows_release.py`.
- **Historical Reports:** Pre-2.5 changelogs, audits, and test reports (`*_2_2.md`, `*_2_3.md`, `*_2_4.md`, and `2.3.1` reports) are preserved in the repository for audit lineage and labeled as historical archives.

## Universal File Attachment System (2.5.8)

Attach documents, spreadsheets, images, and source code directly inside the chat HUD via the **📎** button or drag-and-drop:

- **Documents:** PDF, DOCX, TXT, Markdown (`.md`/`.markdown`), RTF
- **Spreadsheets:** XLSX, CSV, and XLS *(enabled when `xlrd` is installed)*
- **Images:** PNG, JPG/JPEG, WEBP *(EXIF stripped; native vision input on compatible models)*
- **Programming:** PY, JS, TS, HTML, CSS, JSON, XML, SQL *(read-only analysis — never executed)*
- **Security & Privacy:** Extension/MIME/magic-byte validation, ZIP-bomb & macro checks, private per-session temporary staging with guaranteed cleanup, untrusted-input prompt delimiters, conversation-scoped isolation, and strict local-only Ollama privacy (no silent cloud fallback). See `ARCHITECTURE_ATTACHMENTS_2_5_8.md`.

> **Security Scope Note:** Stark Security Protocol Windows file attributes (`attrib +R +H`) and text-pattern filtering are local deterrents and accidental-leak guards, not strong security boundaries against a sufficiently privileged local user. Attachment prompt delimiters are paired with hard read-only tool isolation (`ai_chat_attachments` never auto-executes tools or OS commands).

## Release 2.6.0 — Cinematic Armor Engine & Live Visual File Editor (Current)

- **Modern OpenGL 3.3 Core GLSL PBR Renderer (`jarvis/ui/gpu_viewport.py`):** Cook-Torrance metallic-roughness BRDF, ACES tone mapping, studio IBL reflections, FBO directional shadow map with PCF soft shadows, zero legacy `glBegin`/`glEnd`, and automatic `CPU_QPAINTER_FALLBACK`.
- **51 High-Detail Anatomical `.glb` PBR Models:** `7,740` total triangles with `POSITION` + `NORMAL` + `TEXCOORD_0` and `102` embedded PNG textures (`baseColorTexture` + `metallicRoughnessTexture`), SHA-256 verified against `manifest.json`.
- **Stark Holographic Suit Lab & 34-Item Armory Marketplace:** 7 distinct built-in suits, Custom Suit Workshop (create/save/load/duplicate/customize), hand-pinch & mouse-drag armor attachment, and per-object Hybrid Hand + Mouse interaction.
- **Live Visual File Editor & 112×112 Circle Mode (`jarvis/ui/live_file_editor.py`, `jarvis/ui/mini_orb.py`):** Natural-language open-and-edit commands for `.docx` Word documents and text/code files (including OneDrive folders), shrinking J.A.R.V.I.S. into a glowing circle orb while streaming edits live and saving `.docx` safely with `.bak` backups.
- **Verified Automated Suite (2.6.0):** **222 / 222 PASSED** (`python3 -W error::ResourceWarning -W error::SyntaxWarning -m unittest discover -s tests`), `72 / 72` `.py` files compiled cleanly, `51 / 51` `.glb` checksums verified.
- **2.6.0 Documentation:** See `RELEASE_NOTES_2_6_0.md`, `SECURITY_AUDIT_2_6_0.md`, `TEST_REPORT_2_6.md`, `RELEASE_CHECKLIST.md`, and `WINDOWS_11_VERIFICATION_CHECKLIST_2_6.md`.
- **Live Windows 10/11 & Provider Sign-Off:** Run `.venv\Scripts\python.exe scripts\validate_windows_release.py` (or add `--check-providers` to probe configured live AI providers) on your Windows 10/11 PC.

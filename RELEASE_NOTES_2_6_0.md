# J.A.R.V.I.S. 2.6.0 — Release Notes (Cinematic Armor Engine & Live File Editor)

**Release Version:** `2.6.0` (`jarvis.__version__`)  
**Target Platform:** Windows 10 / Windows 11 (64-bit, Python 3.11+)  
**Release Status:** **RELEASE CANDIDATE — AUTOMATED SUITE PASSED (`222 / 222`), PENDING LIVE WINDOWS 10/11 HARDWARE & LIVE AI PROVIDER SIGN-OFF**

---

## Highlights in 2.6.0

### 1. Cinematic Armor Engine (Modern OpenGL 3.3 Core GLSL PBR)
- **Modern Shader-Based Rendering (`jarvis/ui/gpu_viewport.py`):** Replaced legacy immediate-mode OpenGL (`glBegin`/`glEnd` completely removed) with a modern OpenGL 3.3 Core GLSL PBR pipeline using `VAO`/`VBO`/`EBO`, Cook-Torrance metallic-roughness BRDF, ACES filmic tone mapping, studio IBL reflections, and an FBO directional shadow map pass with PCF soft shadows.
- **51 High-Detail Anatomical PBR `.glb` Assets (`jarvis/assets/armor_models/`):** Upgraded all 51 binary glTF 2.0 `.glb` armor components (`7,740` total triangles) with `POSITION`, `NORMAL`, and `TEXCOORD_0` attributes plus `102` embedded PNG textures (`baseColorTexture` and `metallicRoughnessTexture`), SHA-256 verified against `manifest.json`.
- **Smooth Staggered Assembly & Nanotech Morph:** Added eased staggered kinematic assembly (`step_smooth_assembly`) and real-time hologram-to-solid metallic nanotech morph waves.
- **Accurate Backend Reporting & Automatic CPU Fallback:** The viewport reports its true active runtime backend (`GPU_OPENGL_33_GLSL_PBR` vs. `CPU_QPAINTER_FALLBACK`) and automatically falls back to CPU QPainter on shader compilation or runtime GPU errors without crashing.

### 2. Stark Holographic Suit Lab, Armory Marketplace & Hybrid Input
- **7 Built-In Distinct Suit Holograms:** Mark I, Mark III, Mark VII, Mark XLII, Mark L, Mark LXXXV, and Hulkbuster — each with distinct holographic geometry, reactor style, HUD layout, and animation personality.
- **34-Item `.glb` Stark Armory Marketplace & Custom Suit Workshop:** Create, save, load, duplicate, and customize suits; grab 3D `.glb` armor pieces with hand pinch or mouse drag and auto-snap them onto body attachment points.
- **Per-Object Hybrid Hand + Mouse Interaction:** Independent per-object ownership prevents input fighting while allowing simultaneous mouse + MediaPipe hand control, floating panel drag/resize, and automatic mouse fallback when a webcam is unavailable or disconnects mid-drag.

### 3. Live Visual File Editor & 112×112 Circle Mode
- **Natural-Language Open & Edit Commands (`jarvis/core/command_router.py`, `jarvis/core/computer_control.py`):** Open and edit `.docx` Word documents and text/code files (`.txt`, `.md`, `.py`, `.js`, `.html`, `.css`, `.json`, `.csv`, etc.) using natural commands like *"open [document] and change X to Y"* or *"replace X with Y in [file]"* (with or without quotes, across Desktop, Documents, Downloads, and OneDrive folders).
- **Live Visual Editing + Circle Mode (`jarvis/ui/live_file_editor.py`, `jarvis/ui/mini_orb.py`):** Shrinks J.A.R.V.I.S. into a compact `112×112` glowing Circle Orb while opening the live visual editor window so you can watch edits stream on screen before saving.
- **Safe `.docx` Editing & `.bak` Backups:** `.docx` replacements run through `python-docx` in-place across paragraphs and tables (preserving Word OOXML formatting) and automatically write a `.bak` backup before modifying files.

### 4. Preserved 2.5.x & Core Capabilities
- **Universal File Attachment System (`jarvis/core/attachments/`):** PDF, DOCX, TXT, MD, RTF, XLSX, CSV, XLS, PNG/JPG/WEBP, and 8 source-code languages with strict validation, prompt-injection framing, and local Ollama privacy.
- **13 AI Providers & Multi-Provider Voice Engine:** Google Gemini, OpenAI, Anthropic, Groq, Meta Llama, NVIDIA NIM, Experiential Labs, AgentRouter, OpenRouter, DeepSeek, Mistral, Ollama, and Custom; plus Fish Audio, Edge TTS, OpenAI TTS, Gemini TTS, offline SAPI5, and Clap + *"Wake up Jarvis"* wake detection.
- **Autonomous Execution, Shopping & Creative Studios:** `MissionManager`, `TrustedHumanApprovalAuthority`, `VerificationEngine`, snapshot-bound `ShoppingAgent`, Google Workspace (Gmail/Calendar), Photoshop Album Sheet Studio, and Premiere/CapCut video editing tools.

---

## Verification Summary (Honest Status)

| Check | Status | Details |
|---|---|---|
| Python Compilation (`py_compile`) | **PASSED** | `72 / 72` `.py` files, `0` `SyntaxWarning`s, `0` AST undefined names |
| Headless Automated Suite | **PASSED** | `222 / 222` tests (`-W error::ResourceWarning -W error::SyntaxWarning`) on Linux Python `3.11.2` |
| 3D `.glb` PBR Asset Checksums | **PASSED** | `51 / 51` `.glb` assets (`7,740` triangles, `102` embedded PNGs) SHA-256 verified |
| Static & Dynamic Security Audit | **PASSED** | See `SECURITY_AUDIT_2_6_0.md` (`0` `shell=True`, `0` raw `eval`/`exec`, `0` hardcoded keys) |
| Live Windows 10/11 Desktop Startup & Shutdown | **NOT TESTED** | Must be executed on a real Windows 10/11 PC |
| Live Physical GPU OpenGL 3.3 GLSL Rendering | **NOT TESTED** | Must be executed on a physical Windows GPU (`scripts\validate_windows_release.py`) |
| Live Webcam + MediaPipe & Microphone + Voice | **NOT TESTED** | Requires physical Windows webcam & microphone |
| Live Windows Credential Manager (`WinVaultKeyring`) | **NOT TESTED** | Requires Windows 10/11 OS |
| Live Cloud / Local AI Provider API Connectivity | **NOT TESTED** | Provider integrations verified via mocks/unit tests; live API calls require user keys & network |

---

## Related Documentation
- Consolidated Security Audit: `SECURITY_AUDIT_2_6_0.md`
- Detailed Automated Test Report: `TEST_REPORT_2_6.md`
- Windows 10/11 Live Hardware Verification Checklist: `WINDOWS_11_VERIFICATION_CHECKLIST_2_6.md`
- Release Candidate Checklist: `RELEASE_CHECKLIST.md`

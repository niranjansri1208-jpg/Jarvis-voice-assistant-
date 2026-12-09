# J.A.R.V.I.S. 2.5.8 — Universal File Attachment System Architecture

## 1. Overview
J.A.R.V.I.S. 2.5.8 integrates a modular, security-hardened **Universal File Attachment System** directly into the existing PySide6 HUD (`jarvis/ui/main_window.py`), command pipeline (`jarvis/core/command_router.py`), and multi-provider AI engine (`jarvis/core/ai_brain.py`). No separate application is created, and all existing J.A.R.V.I.S. subsystems, security policies, and provider integrations remain intact.

## 2. Modular Component Layout

```
jarvis/
├── core/
│   ├── attachments/
│   │   ├── __init__.py               # Public exports & package API
│   │   ├── file_validator.py         # Allowlist, MIME/magic-byte validation, ZIP-bomb & macro checks, safe filenames
│   │   ├── document_processor.py     # PDF, DOCX, TXT, Markdown, RTF, and 8 programming languages
│   │   ├── spreadsheet_processor.py  # XLSX, CSV, and conditional XLS (only when xlrd is installed)
│   │   ├── image_processor.py        # PNG, JPG/JPEG, WEBP with EXIF stripping & vision base64 encoding
│   │   ├── attachment_context.py     # Conversation-scoped isolation, untrusted-input framing, privacy indicators
│   │   └── attachment_manager.py     # Lazy ThreadPoolExecutor, private staging, cancel/retry/cleanup/shutdown
│   ├── ai_brain.py                   # Multi-provider attachment & vision dispatch (OpenAI, Anthropic, Gemini, etc.)
│   └── command_router.py             # Conversation-scoped attachment context injection into AI chat
└── ui/
    ├── attachment_bar.py             # AttachmentCardWidget & AttachmentStripWidget (dark futuristic HUD)
    └── main_window.py                # Paperclip button, multi-file picker, drag-and-drop, Clear Chat isolation
```

## 3. Supported File Formats (Implemented & Verified)
Only genuinely implemented formats are exposed by `get_supported_formats()`:

| Category | Formats | Processor |
| :--- | :--- | :--- |
| **Documents** | `.pdf`, `.docx`, `.txt`, `.md`, `.markdown`, `.rtf` | `DocumentProcessor` (`pypdf`/`PyPDF2`, `python-docx`, built-in RTF/UTF-8 decoder) |
| **Spreadsheets** | `.xlsx`, `.csv`, `.xls` *(dynamically enabled only when `xlrd` is installed)* | `SpreadsheetProcessor` (`openpyxl`, `csv`, optional `xlrd`) |
| **Images** | `.png`, `.jpg`, `.jpeg`, `.webp` | `ImageProcessor` (`Pillow`, synchronized `_PILLOW_LIMIT_LOCK` pixel limits, EXIF stripped, bounded resize, vision base64) |
| **Programming** | `.py`, `.js`, `.ts`, `.html`, `.css`, `.json`, `.xml`, `.sql` | `DocumentProcessor` (read-only text extraction; **never executed**) |

## 4. Security & Privacy Architecture
1. **Extension, MIME & Magic-Byte Validation (`file_validator.py`)**:
   - Strict extension allowlist; executable/script/archive formats (`.exe`, `.bat`, `.ps1`, `.sh`, `.zip`, `.docm`, `.xlsm`) are rejected.
   - Binary magic-byte signature verification (`%PDF-`, `PK\x03\x04`, OLE2 `\xD0\xCF\x11\xE0`, PNG, JPEG, WEBP `RIFF...WEBP`).
   - Null-byte rejection for text/source files.
2. **Filename Sanitization & Path Traversal Prevention**:
   - Strips directory components (`../`, `..\\`), Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`), control characters, and symlinks (`Path.is_symlink()` rejected).
3. **ZIP / Decompression Bomb & Macro Protection**:
   - For OOXML containers (`.docx`, `.xlsx`), inspects archive entries before parsing: enforces max archive entries (`2,000`), max uncompressed bytes (`100 MB`), and max compression ratio (`100:1`).
   - Detects embedded VBA macro streams (`vbaProject.bin`, `.bin` macro payloads) and flags them in metadata — macros and scripts are **never executed**.
4. **Private Temporary Staging & Guaranteed Cleanup (`attachment_manager.py`)**:
   - Original user files are never modified, deleted, or overwritten.
   - Staged copies live inside a lazy per-session private staging directory (`0o700` dir / `0o600` file permissions on POSIX; isolated appdata or temp fallback on `OSError`).
   - Guaranteed deletion on individual attachment removal, conversation clear, new chat rotation, and application shutdown (`shutdown_background_services()`).
5. **Prompt Injection Isolation (`attachment_context.py`)**:
   - Extracted content is sanitized against delimiter breakout (`sanitize_untrusted_text`), scanned for injection signals (`detect_prompt_injection_signals`), and wrapped in untrusted delimiters as defense-in-depth. Because prompt delimiters alone cannot guarantee an AI model ignores malicious document text, **hard architectural isolation** enforces safety: attachment-augmented chat turns (`ai_chat_attachments`) are strictly read-only text responses—they never auto-dispatch tools, shell commands, file mutations, or approvals, and outgoing replies still pass through Layer 3 secret redaction.
6. **Conversation Isolation**:
   - Every chat session owns a unique `conversation_id`. Starting a new conversation / clearing chat rotates the `conversation_id` and wipes prior staged files, preventing any cross-conversation leakage.
7. **Local vs. Cloud Privacy Boundaries**:
   - When **Ollama** is active, extraction and inference run locally; `allow_cloud_fallback=False` strictly blocks silent fallback to any cloud provider.
   - The HUD strip displays a clear privacy badge distinguishing local Ollama processing from cloud provider processing (`OpenAI`, `Anthropic`, `Gemini`, `OpenRouter`, `Groq`, `DeepSeek`, `NVIDIA`, `Custom`).

## 5. Asynchronous UI & Concurrency
- `AttachmentManager` lazily initializes a bounded `ThreadPoolExecutor` (`max_workers=2`) only when asynchronous processing is invoked, keeping the PySide6 UI thread responsive during large PDF/XLSX/image extraction.
- Supports concurrent multi-file attachment, real-time progress updates, per-file cancellation (`threading.Event`), error display, and one-click retry (`↻`).

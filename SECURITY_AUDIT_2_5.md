# J.A.R.V.I.S. 2.5.8 — Security Audit Report

- **Version:** `2.5.8` (`jarvis.__version__`)
- **Audit Scope:** Full source-code audit of `jarvis/` (`63` Python files across project, `191` automated unit/security tests across 12 test modules)
- **Execution Environment:** Linux `6.12.105+` (`x86_64`), Python `3.11.2` (`-W error::ResourceWarning -W error::SyntaxWarning`, tested with isolated `HOME`)

## Reconciled Test Module Breakdown (191 / 191 PASSED)
- `tests/test_jarvis.py`: **76**
- `tests/test_security_2_3.py`: **20**
- `tests/test_jarvis_2_4.py`: **15**
- `tests/test_jarvis_2_5_1.py`: **13**
- `tests/test_attachments_2_5_8.py`: **12**
- `tests/test_holographic_armor.py`: **11**
- `tests/test_jarvis_2_5.py`: **10**
- `tests/test_windows_validation_2_5_7.py`: **10**
- `tests/test_human_auth_2_3_1.py`: **9**
- `tests/test_stark_suit_lab.py`: **4**
- `tests/test_final_interaction_engine.py`: **6**
- `tests/test_shopping_agent.py`: **5**
- **Sum:** `76 + 20 + 15 + 13 + 12 + 10 + 10 + 10 + 9 + 5 = 191`

## 1. Human Approval Authority & Replay Protection
- **Mechanism:** `PermissionManager` (`jarvis/core/permission_manager.py`) enforces thread-affine UI dialog attestation (`UIInteractionProof`), HMAC-signed challenge binding (`RISK:action_type` + canonical argument hash), short-lived single-use challenges, and lock-protected atomic token consumption.
- **Verification:**
  - Concurrent approval consumption race (8 threads, 1 winner, 7 denied): **PASSED** (`tests/test_jarvis_2_5.py`).
  - Cart mutation during checkout (fingerprint mismatch) & approval token replay rejection: **PASSED** (`tests/test_jarvis_2_5_1.py`, `tests/test_shopping_agent.py`).

## 2. Shopping Agent Order-Lifecycle & Cart Data Integrity
- **Mechanism:** `ShoppingAgent` (`jarvis/core/shopping_agent.py`) binds each checkout order to a unique `snapshot_id` (`SNAP-XXXX-...`) and tracks explicit `OrderStatus` states (`PENDING`, `CHECKOUT_OPENED`, `USER_CONFIRMED`, `CANCELLED`).
- **Controls:**
  - `confirm_order_completed()` and `cancel_order(..., clear_cart=True)` deduct **only** the confirmed/cancelled order snapshot quantities from the current cart via `_deduct_order_snapshot_from_cart_locked()`, never clearing new products or additional quantities added after checkout opened.
  - Concurrent `confirm_order_completed()` race (8 threads): exactly 1 thread confirms and deducts snapshot quantities once; 7 fail closed without double-deduction (`tests/test_jarvis_2_5_1.py`).
  - Repeated confirmation and repeated cancellation are both rejected atomically under lock.
  - Zero payment credentials (`card_number`, `cvv`, `pin`, `upi_pin`, `otp`, `bank_account`) are stored.
  - **Status:** **PASSED (Automated)**

## 3. Untrusted URL Handling
- **Control:** `is_safe_http_url()` (`jarvis/core/security.py`) and strict URI-scheme validation in `ComputerController.open_website()` (`jarvis/core/computer_control.py`) block `javascript:`, `file://`, `data:`, `vbscript:`, `ftp:`, and CRLF-injected URLs.
- **Status:** **PASSED (Automated — `tests/test_jarvis_2_5.py`, `tests/test_jarvis_2_5_1.py`)**

## 4. Subprocess Execution & Dynamic Code Evaluation
- **Static AST Audit:** `0` occurrences of `shell=True` and `0` occurrences of raw `eval()`/`exec()` across `jarvis/`.
- **Mission Cancellation & Subprocess Cleanup:** `MissionManager.register_subprocess()` + `cancel_mission()` terminate active child processes cleanly (`tests/test_jarvis_2_5.py`, `tests/test_jarvis_2_5_1.py`).
- **Status:** **PASSED (Automated)**

## 5. Filesystem, Archive & OAuth Token Hygiene
- **Filesystem & Archive Guard:** `SecureFilesystemGuard` and `validate_and_extract_archive()` block `..` traversal, symlinks, Zip-Slip, and Tar-Slip (`tests/test_security_2_3.py`, `tests/test_jarvis_2_4.py`).
- **Secret Redaction:** `sanitize_secret_text()` redacts OpenAI (`sk-...`), NVIDIA (`nvapi-...`), Google (`AIza...`), and OAuth Bearer (`ya29....`) tokens.
- **Live Windows Checks:** NTFS junction (`mklink /J`), `icacls` ACL verification, Windows Credential Manager (`WinVaultKeyring`), live GUI/GPU rendering, microphone, webcam, and shutdown lifecycle remain **NOT TESTED** pending Windows 11 host execution via `scripts/validate_windows_release.py`.

## 6. Source-Code Protection — Honest Scope & Threat Model
- **Mechanism:** `StarkSecurityProtocol` (`jarvis/core/security.py`) applies Windows read-only/hidden file attributes (`attrib +r` / `attrib +h +r`), pre-brain regex prompt filtering, outgoing text-pattern leak redaction, and an internal file/shell self-protection guard.
- **Limitation (Not a Privilege Boundary):** Read-only/hidden file attributes and text-pattern filtering are **useful local deterrents and accidental-leak guards**, NOT strong cryptographic or OS-level security boundaries. They cannot prevent a sufficiently privileged local user or process with filesystem access from reading, copying, or modifying local Python source files.

## 7. Universal File Attachment Security Controls (2.5.8)
- **Strict Validation:** Allowlisted extensions, MIME checking, magic-byte verification, null-byte rejection, symlink blocking, and Windows reserved-name/path-traversal sanitization (`jarvis/core/attachments/file_validator.py`).
- **Thread-Safe Image Pixel Limits:** `ImageProcessor` (`jarvis/core/attachments/image_processor.py`) synchronizes Pillow's global `Image.MAX_IMAGE_PIXELS` via `_PILLOW_DECODE_LOCK` (`threading.RLock`) and enforces per-instance `width * height <= max_pixels` checks before decoding pixels, preventing concurrent attachment workers from interfering (`test_10_concurrent_image_processor_pixel_limits_thread_safe`).
- **Decompression Bomb & Macro Defenses:** OOXML archives (`.docx`, `.xlsx`) checked for max entries (`2,000`), max uncompressed size (`100 MB`), max ratio (`100:1`), and embedded VBA macro streams (flagged, never executed).
- **Prompt Injection Defense-in-Depth & Hard Tool Isolation:**
  - Delimiter-breakout tags (`<<<UNTRUSTED_ATTACHMENT_*>>>`, `<|system|>`) are neutralized via `sanitize_untrusted_text()`, and suspicious instruction patterns are surfaced via `detect_prompt_injection_signals()`.
  - Because prompt delimiters alone cannot guarantee an AI model ignores malicious document text, **hard architectural isolation** enforces safety: attachment-augmented chat turns (`ai_chat_attachments`) are strictly read-only text responses—they never auto-dispatch `CommandRouter` tools, OS/shell commands, file modifications, or approval-gated actions, and outgoing replies still pass through Layer 3 secret redaction (`test_11_attachment_prompt_injection_delimiter_escape_and_tool_isolation`).
- **Conversation Isolation & Guaranteed Temp Cleanup:** Conversation IDs rotate on chat clear; staged temporary files are stored privately (`0o700`/`0o600` on POSIX) and wiped on remove, clear, and shutdown.
- **No Silent Cloud Leakage:** Local Ollama sessions never silently fall back to cloud APIs when `allow_cloud_fallback=False`.

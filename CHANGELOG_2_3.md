> **[HISTORICAL ARCHIVE — Preserved for version lineage; superseded by J.A.R.V.I.S. 2.5.1 current reports (`TEST_REPORT_2_5.md`, `SECURITY_AUDIT_2_5.md`, `RELEASE_NOTES_2_5.md`, `WINDOWS_11_VERIFICATION_CHECKLIST_2_5.md`).]**

# Changelog — J.A.R.V.I.S. 2.3

## [2.3.0] — 2026-12-04

### Security
- **Cryptographic Single-Use Approval Tokens (`jarvis/core/permission_manager.py`):** Replaced deterministic approval keys with HMAC-SHA256-signed `secrets.token_urlsafe(24)` tokens bound to `(mission_id, action_id, action_type, args_hash)`, with atomic lock-protected single-use consumption, TTL expiration, explicit revocation (`DENIED_REVOKED`), and a strict human-only approver allowlist (`user`, `ui_dialog`, `explicit_user`).
- **Centralized Pending-Action Authorization (`permission_manager.py`, `computer_control.py`, `google_workspace.py`, `main_window.py`):** Routed UI-confirmed pending actions (`power`, `shell`, `file`, `open_file`, `gmail_send`, `usb_memory_backup`, `autonomous_visual`) through `PermissionManager.authorize_pending_action()`.
- **Filesystem Hardening (`jarvis/core/security.py`, `computer_control.py`, `code_builder.py`):** Added `SecureFilesystemGuard` providing canonical path validation, workspace-root confinement, `..` traversal & null-byte blocking, POSIX symlink + Windows `FILE_ATTRIBUTE_REPARSE_POINT` blocking, `O_NOFOLLOW` safe reads, atomic `tempfile` + `fsync` + pre-replace TOCTOU re-check + `os.replace`, and SHA-256 content-integrity verification.
- **OAuth 2.0 Hardening (`jarvis/core/google_workspace.py`):** Narrowed calendar scope to `calendar.events`, serialized token refresh under `threading.RLock()` with cached-credential reuse, fixed `disconnect()` to clear `_session_token_json` and `_cached_creds`, purged credentials on revoked refresh errors, and tightened `credentials.json` OS permissions.
- **Secret-Free Logging (`jarvis/core/security.py`, `main.py`):** Added `SecretRedactingLogFilter` to the root logger and sanitized unhandled exception crash logs.

### Reliability & Concurrency
- **Evidence-Based Mission Verification (`jarvis/core/verification_engine.py`, `autonomous_agent.py`):** Prevented `"done"` from self-verifying, added file content-integrity checks, and integrated `verify_mission_goal()` into both structured (`execute_goal`) and visual (`execute_visual_goal`) mission pathways with explicit `PARTIALLY_COMPLETED`, `SUCCESS_UNVERIFIED`, `FAILED`, and `SUCCESS_VERIFIED` outcomes.
- **Shared Desktop Lock & Cross-Agent Exclusivity (`jarvis/core/mission_manager.py`, `autonomous_agent.py`):** Prevented concurrent `autonomous` and `visual_autonomous` desktop missions, enforced desktop locking around side effects, fixed mid-execution cancellation state transitions (`CANCELLED -> VERIFYING` guard), automatically revoked approvals on mission end, and pruned dead worker threads.
- **UI Thread Safety (`jarvis/ui/main_window.py`, `jarvis/ui/dialogs.py`):** Replaced worker-thread `QTimer.singleShot` with Qt `Signal(bool, str)` in `SettingsDialog`, added overlap guards and duplicate-notification suppression for weather/email/reminder pollers, moved confirmed visual missions off the Qt GUI thread, added `AutonomousMissionDialog.closeEvent()` cleanup, and added `shutdown_background_services()` for clean app exit.

### Testing & Documentation
- Added `tests/test_security_2_3.py` covering all 20 security, concurrency, verification, OAuth, filesystem, UI thread-safety, and end-to-end regression domains.
- Added `SECURITY_AUDIT_2_3.md`, `TEST_REPORT_2_3.md`, and `RELEASE_CHECKLIST_2_3.md`.

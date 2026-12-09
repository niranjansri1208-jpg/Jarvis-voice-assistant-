> **[HISTORICAL ARCHIVE — Preserved for version lineage; superseded by J.A.R.V.I.S. 2.5.1 current reports (`TEST_REPORT_2_5.md`, `SECURITY_AUDIT_2_5.md`, `RELEASE_NOTES_2_5.md`, `WINDOWS_11_VERIFICATION_CHECKLIST_2_5.md`).]**

# J.A.R.V.I.S. 2.2 Changelog

## Security Fixes
- **Removed GUI approval bypass (`jarvis/core/autonomous_agent.py`)**: `execute_visual_goal()` no longer auto-approves GUI actions when `approval_callback` is missing; missing callbacks default to `DENY` (`REQUIRES_APPROVAL`).
- **Expiring, single-use scoped approvals (`jarvis/core/permission_manager.py`)**: Added TTL expiration (`ttl_seconds`), reuse rejection (`DENIED_REUSED`), expiration rejection (`DENIED_EXPIRED`), and immediate pre-execution revalidation.
- **Eliminated silent plaintext OAuth token fallback (`jarvis/core/google_workspace.py`)**: When OS Keyring is unavailable, tokens remain in private in-memory session storage instead of silently writing plaintext `google_token.json` to disk.
- **Path traversal & overwrite protection (`jarvis/core/computer_control.py`)**: Explicitly blocks `..` traversal in source/destination paths, symlink bypasses, and unintended overwrites of existing files on `create_file` without `HIGH`-risk confirmation.
- **SQLite connection cleanup (`jarvis/database.py`)**: Context-managed `_connect()` always closes connections cleanly (zero `ResourceWarning`s).

## Autonomy & UI Improvements
- **Honest mission outcomes (`jarvis/core/verification_engine.py`, `autonomous_agent.py`)**: Added `MissionOutcome` (`SUCCESS_VERIFIED`, `SUCCESS_UNVERIFIED`, `FAILED`, `CANCELLED`, `TIMED_OUT`, `REQUIRES_APPROVAL`, `PARTIALLY_COMPLETED`) and `verify_mission_goal()` so AI-reported `"done"` is never treated as independent proof of success.
- **Mission Control UI (`jarvis/ui/dialogs.py`)**: Added Mission Goal display, thread-safe Qt approval dialog bridge for HIGH-risk actions, and honest verification color badges (green ONLY for `VERIFIED`, amber for `UNVERIFIED`, red for `FAILED`/`CANCELLED`).

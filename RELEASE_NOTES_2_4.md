> **[HISTORICAL ARCHIVE — Preserved for version lineage; superseded by J.A.R.V.I.S. 2.5.1 current reports (`TEST_REPORT_2_5.md`, `SECURITY_AUDIT_2_5.md`, `RELEASE_NOTES_2_5.md`, `WINDOWS_11_VERIFICATION_CHECKLIST_2_5.md`).]**

# Release Notes — J.A.R.V.I.S. 2.4.1

**Release Date:** 2026-12-05

## Highlights
- **Phase 1 — Hardened Human Approval Authority:** Removed caller-provided Boolean trust (`attest_approval(ch, ui_dialog_verified=True)` fails closed), enforced UI-thread affinity (`ui_thread_id`) + dialog-scoped `UIInteractionProof`, added permission scope binding, and added an optional out-of-process OS approval broker hook (`os_approval_verifier`).
- **Phase 2 — Mission Execution Integrity:** Added `MissionState.VERIFICATION_FAILED`, mission idempotency keys blocking duplicate execution, active subprocess registration & immediate termination on cancellation, and stale-callback protection (`is_stale_callback`).
- **Phase 3 — Archive & Filesystem Hardening:** Added `validate_and_extract_archive()` (Zip-Slip / Tar-Slip / symlink-in-archive protection with atomic SHA-256 writes) alongside `SecureFilesystemGuard`.
- **Phase 4 — Secret-Free Errors & Mission History:** Applied `sanitize_secret_text()` across OAuth error responses, mission action records, and cancellation logs.
- **Phase 5 & 6 — Concurrency & Qt UI Safety:** Added singleton duplicate-dialog prevention (`_open_singleton_dialog`), destroyed-widget guards, keyboard controls on the 3D armor viewport, and clean worker/dialog shutdown.
- **Phase 7 — 51-Module Binary glTF 2.0 (`.glb`) Holographic Armor System:** Added `head_neck` ("Neck Collar Assembly"), generated 51 real original binary glTF 2.0 (`.glb`) 3D assets with SHA-256 manifest checksums and pre-load validation (`validate_glb_asset()`), Hall of Armor 6-suit scrolling (Mark III through Mark 85), and *"holographic experience"* voice activation.
- **Phase 8–10 — Reconciled Testing & Packaging:** **135 / 135** automated tests passing with `-W error::ResourceWarning`, version bumped to `2.4.1`, and reconciled Windows 11 verification checklist.

## 2.4.1 — Hall of Armor Hand-Swipe Suit Scrolling
- Added single open-palm `SWIPE_RIGHT` (`SWIPE_NEXT`) and `SWIPE_LEFT` (`SWIPE_PREV`) gesture detection to `HandGestureProcessor` with configurable travel/speed/vertical thresholds, 1.0s cooldown, and `mirror_swipe` flag.
- Wired swipe events in `HologramArmorDialog._on_gesture_state()` to `_next_suit()` / `_prev_suit()` (only when no part is selected) with gesture status feedback and event log entries.

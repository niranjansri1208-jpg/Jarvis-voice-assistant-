r"""Executable Windows 10/11 Live Release Validation Harness for J.A.R.V.I.S. 2.6.0.

Run on Windows 10/11 inside `.venv`:
    .venv\Scripts\python.exe scripts\validate_windows_release.py

Status semantics:
- PASSED: The actual operation succeeded on the target platform.
- FAILED: The required component/hardware exists, but the operation failed or used an unsupported backend.
- NOT TESTED: Platform, hardware, permission, or desktop prerequisites are genuinely unavailable.

Windows 10 (build < 22000) and Windows 11 (build >= 22000) are detected separately;
Windows 10 is NEVER marked eligible for Windows 11 sign-off.
"""

from __future__ import annotations

import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TRUSTED_WINVAULT_MODULE = "keyring.backends.Windows"
TRUSTED_WINVAULT_CLASS = "WinVaultKeyring"

BROAD_UNAUTHORIZED_PRINCIPALS = frozenset(
    {
        "everyone",
        "world",
        "users",
        r"builtin\users",
        "authenticated users",
        r"nt authority\authenticated users",
        "interactive",
        r"nt authority\interactive",
        "guests",
        r"builtin\guests",
        "anonymous logon",
        r"nt authority\anonymous logon",
        "domain users",
    }
)

OS_SYSTEM_PRINCIPALS = frozenset(
    {
        r"nt authority\system",
        "system",
        r"builtin\administrators",
    }
)


@dataclass(frozen=True)
class PlatformInfo:
    os_name: str
    release: str
    version: str
    build: int
    python_version: str
    is_windows: bool
    is_windows_10: bool
    is_windows_11: bool
    display_label: str

    @property
    def report_filename(self) -> str:
        if self.is_windows_11:
            return "WINDOWS_11_LIVE_VALIDATION_RESULT.md"
        if self.is_windows:
            return "WINDOWS_10_VALIDATION_RESULT.md"
        return "NON_WINDOWS_VALIDATION_RESULT.md"


def detect_windows_platform(
    *,
    os_name_override: Optional[str] = None,
    system_override: Optional[str] = None,
    release_override: Optional[str] = None,
    version_override: Optional[str] = None,
    build_override: Optional[int] = None,
    python_version_override: Optional[str] = None,
) -> PlatformInfo:
    """Detect exact OS platform and distinguish Windows 10 (build < 22000) from Windows 11 (build >= 22000)."""
    effective_os = os_name_override if os_name_override is not None else os.name
    sys_name = system_override if system_override is not None else platform.system()
    rel = release_override if release_override is not None else platform.release()
    ver = version_override if version_override is not None else platform.version()
    py_ver = python_version_override if python_version_override is not None else platform.python_version()
    is_win = effective_os == "nt"

    build = 0
    if build_override is not None:
        build = int(build_override)
    elif is_win:
        if hasattr(sys, "getwindowsversion"):
            try:
                build = int(sys.getwindowsversion().build)  # type: ignore[attr-defined]
            except Exception:
                build = 0
        if build == 0:
            parts = ver.split(".")
            if len(parts) >= 3 and parts[2].isdigit():
                build = int(parts[2])

    is_win11 = is_win and build >= 22000
    is_win10 = is_win and (10240 <= build < 22000)
    if is_win11:
        label = f"Windows 11 (Build {build})"
    elif is_win10:
        label = f"Windows 10 (Build {build})"
    elif is_win:
        label = f"Windows {rel} (Build {build})"
    else:
        label = f"{sys_name} {rel}"

    return PlatformInfo(
        os_name=sys_name,
        release=rel,
        version=ver,
        build=build,
        python_version=py_ver,
        is_windows=is_win,
        is_windows_10=is_win10,
        is_windows_11=is_win11,
        display_label=label,
    )


def _strip_leading_target_path(line: str, target_path: str) -> str:
    """Strip a leading Windows/POSIX file path prefix from an icacls ACE line safely."""
    stripped = line.strip()
    if target_path:
        norm_target = target_path.strip()
        if norm_target and stripped.lower().startswith(norm_target.lower()):
            return stripped[len(norm_target) :].strip()
    # Fallback when target_path was not provided or formatted differently (e.g. drive path or UNC path)
    if stripped.startswith("\\\\") or (len(stripped) >= 3 and stripped[1] == ":" and stripped[2] in ("\\", "/")):
        # Find the first whitespace followed by a token containing ':('
        idx = 0
        while idx < len(stripped):
            sp = stripped.find(" ", idx)
            if sp == -1:
                break
            rest = stripped[sp:].strip()
            if ":(" in rest:
                return rest
            idx = sp + 1
    return stripped


def verify_icacls_output(
    icacls_stdout: str,
    current_user: str,
    target_path: str = "",
    *,
    inheritance_disabled: Optional[bool] = None,
) -> tuple[bool, str]:
    """Strictly verify NTFS ACL hardening:
    1. Explicit NTFS DACL protection (`AreAccessRulesProtected == True`) when supplied.
    2. Zero `(I)` inherited ACE markers in `icacls` output.
    3. Zero unauthorized broad principals (Everyone, BUILTIN\\Users, Authenticated Users, Guests, etc.).
    4. Zero unexpected non-owner user accounts (only current owner or OS-retained SYSTEM/Administrators).
    5. Current user holds explicit Full Control `(F)` permission.
    """
    user_clean = (current_user or "").strip().lower()
    if not user_clean:
        return False, "Current username is empty; cannot verify owner ACL."

    if inheritance_disabled is False:
        return False, "NTFS DACL inheritance is still enabled (AreAccessRulesProtected=False)."

    ace_entries: list[tuple[str, str]] = []
    for raw_line in (icacls_stdout or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        low = line.lower()
        if low.startswith("successfully processed") or low.startswith("processed "):
            continue
        line = _strip_leading_target_path(line, target_path)
        if ":(" not in line:
            continue
        principal, perms_rest = line.rsplit(":(", 1)
        principal_clean = principal.strip()
        perms_clean = "(" + perms_rest.strip()
        if principal_clean:
            ace_entries.append((principal_clean, perms_clean))

    if not ace_entries:
        return False, "No valid ACE entries parsed from icacls output."

    owner_short = user_clean.rsplit("\\", 1)[-1]
    owner_full_control = False
    for principal, perms in ace_entries:
        p_low = principal.lower()
        p_short = p_low.rsplit("\\", 1)[-1]
        perms_low = perms.lower()

        if "(i)" in perms_low:
            return False, f"Inherited permission '(I)' still present for '{principal}': {perms}"

        if p_low in BROAD_UNAUTHORIZED_PRINCIPALS or p_short in BROAD_UNAUTHORIZED_PRINCIPALS:
            return False, f"Unauthorized broad principal present in ACL: '{principal}:{perms}'"

        if p_low == user_clean or p_short == owner_short:
            if "(f)" not in perms_low:
                return False, f"Owner '{principal}' lacks expected Full Control '(F)': {perms}"
            owner_full_control = True
        elif p_low not in OS_SYSTEM_PRINCIPALS:
            return False, f"Unexpected non-owner principal present in ACL: '{principal}:{perms}'"

    if not owner_full_control:
        return False, f"Current user '{current_user}' not found with Full Control '(F)' in hardened ACL."

    dacl_note = "AreAccessRulesProtected=True, " if inheritance_disabled is True else ""
    return True, f"{dacl_note}zero inherited ACEs, broad principals absent, owner '{current_user}' (F) verified ({len(ace_entries)} ACE(s))"


def check_windows_icacls_hardening(
    is_windows: bool,
    cred_probe: Optional[Path] = None,
    harden_fn: Any = None,
    run_fn: Any = None,
    current_user: Optional[str] = None,
) -> tuple[str, str]:
    """Verify Windows NTFS ACL hardening: DACL AreAccessRulesProtected=True + strict icacls ACE inspection."""
    if not is_windows:
        return "NOT TESTED", "Requires Windows 10/11 host"

    runner = run_fn or subprocess.run
    user_name = current_user if current_user is not None else (os.environ.get("USERNAME") or "")
    target = cred_probe
    temp_ctx = None
    if target is None:
        temp_ctx = tempfile.TemporaryDirectory()
        target = Path(temp_ctx.name) / "cred_probe.json"
        target.write_text("{}", encoding="utf-8")
    try:
        if harden_fn is not None:
            harden_fn(target)
        else:
            from jarvis.core.google_workspace import GoogleWorkspaceClient
            GoogleWorkspaceClient._harden_file_permissions(target)

        # 1. Query actual NTFS DACL protection flag (AreAccessRulesProtected) via PowerShell Get-Acl
        escaped_path = str(target).replace("'", "''")
        ps_cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            f"(Get-Acl -LiteralPath '{escaped_path}').AreAccessRulesProtected",
        ]
        dacl_proc = runner(ps_cmd, capture_output=True, text=True)
        dacl_out = (dacl_proc.stdout or "").strip().lower()
        if dacl_proc.returncode != 0 or dacl_out not in ("true", "false"):
            return "FAILED", f"Failed to verify NTFS DACL AreAccessRulesProtected (rc={dacl_proc.returncode}, out={dacl_out!r})"
        inheritance_disabled = dacl_out == "true"

        # 2. Query icacls ACE list and verify owner (F), no (I), no broad/non-owner principals
        acl_check = runner(["icacls", str(target)], capture_output=True, text=True)
        if acl_check.returncode != 0:
            return "FAILED", f"icacls returned non-zero exit code {acl_check.returncode}"
        ok_acl, detail = verify_icacls_output(
            acl_check.stdout or "",
            user_name,
            target_path=str(target),
            inheritance_disabled=inheritance_disabled,
        )
        return ("PASSED" if ok_acl else "FAILED"), detail
    except FileNotFoundError as exc:
        return "NOT TESTED", f"Windows ACL tool unavailable ({exc})"
    except Exception as exc:
        return "FAILED", f"NTFS ACL verification error: {exc}"
    finally:
        if temp_ctx is not None:
            temp_ctx.cleanup()


def is_genuine_winvault_backend(backend: Any, trusted_cls: Any = None) -> tuple[bool, str]:
    """Verify backend is the genuine keyring.backends.Windows.WinVaultKeyring (not a same-name fake class)."""
    cls = type(backend)
    cls_name = cls.__name__
    cls_mod = getattr(cls, "__module__", "")

    if cls_name != TRUSTED_WINVAULT_CLASS or cls_mod != TRUSTED_WINVAULT_MODULE:
        return False, f"Untrusted keyring backend '{cls_mod}.{cls_name}' (expected {TRUSTED_WINVAULT_MODULE}.{TRUSTED_WINVAULT_CLASS})"

    if trusted_cls is not None:
        if not isinstance(backend, trusted_cls):
            return False, f"Backend instance failed isinstance check against trusted {TRUSTED_WINVAULT_CLASS}"
        return True, f"{cls_mod}.{cls_name}"

    try:
        import keyring.backends.Windows as win_backends  # type: ignore

        real_cls = getattr(win_backends, TRUSTED_WINVAULT_CLASS, None)
        if real_cls is None or not isinstance(backend, real_cls):
            return False, f"Backend '{cls_mod}.{cls_name}' is not a genuine keyring.backends.Windows.WinVaultKeyring instance"
    except ImportError as exc:
        return (
            False,
            f"Cannot verify genuine {TRUSTED_WINVAULT_MODULE}.{TRUSTED_WINVAULT_CLASS}: module import failed ({exc})",
        )

    return True, f"{cls_mod}.{cls_name}"


def check_windows_credential_manager(
    is_windows: bool,
    keyring_mod: Any = None,
    *,
    trusted_winvault_cls: Any = None,
) -> tuple[str, str]:
    """Verify Windows Credential Manager strictly via genuine keyring.backends.Windows.WinVaultKeyring."""
    if not is_windows:
        return "NOT TESTED", "Requires Windows 10/11 host"

    if keyring_mod is None:
        try:
            import keyring as keyring_mod  # type: ignore
        except ImportError as exc:
            return "NOT TESTED", f"keyring package not installed ({exc})"

    try:
        backend = keyring_mod.get_keyring()
    except Exception as exc:
        return "FAILED", f"Could not query keyring backend: {exc}"

    ok_backend, backend_desc = is_genuine_winvault_backend(backend, trusted_cls=trusted_winvault_cls)
    if not ok_backend:
        return "FAILED", backend_desc

    svc = "JARVIS_AI_Validation_2_5_7"
    user = "validation_probe"
    secret = "ok-2.6.0"
    cleanup_err: Optional[str] = None
    try:
        keyring_mod.set_password(svc, user, secret)
        got = keyring_mod.get_password(svc, user)
        if got != secret:
            return "FAILED", f"WinVaultKeyring round-trip mismatch (expected {secret!r}, got {got!r})"
    except Exception as exc:
        return "FAILED", f"WinVaultKeyring credential operation failed: {exc}"
    finally:
        try:
            keyring_mod.delete_password(svc, user)
        except Exception as exc:
            cleanup_err = str(exc)

    if cleanup_err:
        return "FAILED", f"WinVaultKeyring cleanup delete_password failed: {cleanup_err}"
    try:
        after = keyring_mod.get_password(svc, user)
        if after is not None:
            return "FAILED", "WinVaultKeyring probe credential still present after delete_password"
    except Exception as exc:
        return "FAILED", f"WinVaultKeyring post-delete verification failed: {exc}"

    return "PASSED", f"backend={backend_desc} (set/get/delete + cleanup verified)"


def check_microphone_lifecycle(
    is_windows: bool,
    list_mics_fn: Any = None,
    sd_mod: Any = None,
) -> tuple[str, str]:
    """Verify live microphone detection and InputStream open/close (absent hardware -> NOT TESTED; driver error -> FAILED)."""
    if not is_windows:
        return "NOT TESTED", "Requires Windows 10/11 host with microphone"

    if sd_mod is None:
        try:
            import sounddevice as sd_mod  # type: ignore
        except ImportError as exc:
            return "NOT TESTED", f"sounddevice not installed ({exc})"

    if list_mics_fn is None:
        try:
            from jarvis.core.voice_engine import list_microphones as list_mics_fn
        except ImportError as exc:
            return "NOT TESTED", f"voice_engine unavailable ({exc})"

    try:
        mics = list_mics_fn()
    except Exception as exc:
        return "FAILED", f"Microphone enumeration failed: {exc}"

    if not mics:
        return "NOT TESTED", "No microphone hardware detected"

    try:
        with sd_mod.InputStream(samplerate=16000, channels=1, dtype="float32", blocksize=1024):
            time.sleep(0.05)
        return "PASSED", f"{len(mics)} input device(s) detected; InputStream open/close succeeded"
    except Exception as exc:
        return "FAILED", f"Microphone detected ({len(mics)}), but InputStream failed: {exc}"


def check_webcam_and_mediapipe(
    is_windows: bool,
    cv2_mod: Any = None,
    mp_mod: Any = None,
) -> tuple[str, str]:
    """Verify live webcam frame capture and MediaPipe Hands readiness (absent camera -> NOT TESTED; read/API error -> FAILED)."""
    if not is_windows:
        return "NOT TESTED", "Requires Windows 10/11 host with webcam"

    if cv2_mod is None:
        try:
            import cv2 as cv2_mod  # type: ignore
        except ImportError as exc:
            return "NOT TESTED", f"opencv-python (cv2) not installed ({exc})"

    if mp_mod is None:
        try:
            import mediapipe as mp_mod  # type: ignore
        except ImportError as exc:
            return "NOT TESTED", f"mediapipe not installed ({exc})"

    cap = None
    try:
        cap = cv2_mod.VideoCapture(0)
        opened = bool(cap and cap.isOpened())
        if not opened:
            return "NOT TESTED", "No accessible webcam hardware detected at index 0"
        ok_frame, _frame = cap.read()
        if not ok_frame:
            return "FAILED", "Webcam opened, but frame read failed"
    except Exception as exc:
        return "FAILED", f"Webcam capture operation failed: {exc}"
    finally:
        if cap is not None:
            try:
                cap.release()
            except Exception:
                pass

    if not hasattr(mp_mod, "solutions"):
        return "FAILED", f"mediapipe ({getattr(mp_mod, '__version__', 'installed')}) missing solutions API"
    return "PASSED", f"camera_frame=ok, mediapipe={getattr(mp_mod, '__version__', 'installed')}"




def check_windows_gpu_glsl_pbr(plat: PlatformInfo) -> tuple[str, str]:
    """Verify real OpenGL 3.3 Core GLSL PBR shader compilation & rendering on an actual Windows GPU."""
    if not plat.is_windows:
        return "NOT TESTED", f"Requires Windows 10/11 desktop with physical GPU driver (current host: {plat.os_name})"
    try:
        from PySide6.QtWidgets import QApplication
        from jarvis.core.armor_assembly import ArmorAssemblyEngine
        from jarvis.core.interaction_controller import HologramInteractionController
        from jarvis.ui.gpu_viewport import probe_gpu_opengl_libraries
        from jarvis.ui.hologram_experience import Armor3DViewportWidget
    except ImportError as exc:
        return "NOT TESTED", f"PySide6/OpenGL dependencies unavailable ({exc})"

    libs_ok, _ = probe_gpu_opengl_libraries()
    if not libs_ok:
        return "NOT TESTED", "PySide6.QtOpenGLWidgets or PyOpenGL not installed"

    try:
        app = QApplication.instance() or QApplication([])
        engine = ArmorAssemblyEngine()
        interaction = HologramInteractionController()
        vp = Armor3DViewportWidget(engine=engine, interaction=interaction)
        vp.resize(640, 480)
        vp.show()
        app.processEvents()
        if vp._gpu_canvas is not None:
            vp._gpu_canvas.makeCurrent()
            vp._gpu_canvas.initializeGL()
            vp._gpu_canvas.resizeGL(640, 480)
            vp._gpu_canvas.paintGL()
            vp._gpu_canvas.doneCurrent()
        app.processEvents()
        backend = vp.renderer_backend
        device = vp._gpu_canvas.renderer_device_name if vp._gpu_canvas is not None else ""
        gl_ver = vp._gpu_canvas.gl_version_str if vp._gpu_canvas is not None else ""
        tris = vp.last_gpu_triangles_drawn
        vp.close()
        app.processEvents()
        if backend == "GPU_GLSL_PBR_ACTIVE" and tris > 0:
            return "PASSED", f"backend={backend}, gpu={device or 'detected'}, gl={gl_ver or '3.3+'}, tris={tris}"
        reason = vp._gpu_canvas.fallback_reason if vp._gpu_canvas is not None else "GPU canvas unavailable"
        return "FAILED", f"GPU GLSL PBR did not activate (backend={backend}, reason={reason})"
    except Exception as exc:
        return "FAILED", f"Live Windows GPU GLSL PBR check raised: {exc}"


def render_validation_report(
    plat: PlatformInfo,
    results: list[tuple[str, str, str]],
    timestamp: Optional[str] = None,
) -> str:
    """Render an accurate, honest Markdown validation report."""
    passed = sum(1 for _, s, _ in results if s == "PASSED")
    failed = sum(1 for _, s, _ in results if s == "FAILED")
    not_tested = sum(1 for _, s, _ in results if s == "NOT TESTED")

    if plat.is_windows_11:
        eligibility = "YES (all checks passed)" if (failed == 0 and not_tested == 0) else "NO (pending failed/untested checks)"
    elif plat.is_windows_10:
        eligibility = "NO (Windows 10 host — Windows 11 required for Windows 11 sign-off)"
    else:
        eligibility = f"NO (Non-Windows host: {plat.os_name})"

    ts = timestamp or datetime.now().isoformat(timespec="seconds")
    lines = [
        "# J.A.R.V.I.S. 2.6.0 — Live Platform Validation Result",
        "",
        f"- **Timestamp:** {ts}",
        f"- **Platform:** {plat.display_label}",
        f"- **Exact OS Version:** {plat.os_name} {plat.release} ({plat.version})",
        f"- **Python Version:** {plat.python_version}",
        f"- **Windows 11 Sign-Off Eligible:** {eligibility}",
        f"- **Summary:** {passed} PASSED | {failed} FAILED | {not_tested} NOT TESTED",
        "",
        "| Check | Status | Details |",
        "|---|---|---|",
    ]
    for name, st, det in results:
        lines.append(f"| {name} | **{st}** | {det} |")
    return "\n".join(lines) + "\n"


def _record(results: list[tuple[str, str, str]], name: str, status: str, detail: str) -> None:
    results.append((name, status, detail))
    print(f"[{status:10s}] {name}: {detail}")



def check_live_ai_providers(run_live_probe: bool = False) -> tuple[str, str]:
    """Optionally probe configured AI providers when --check-providers is passed."""
    if not run_live_probe:
        return (
            "NOT TESTED",
            "Run with --check-providers on a networked machine with configured API keys or local Ollama",
        )
    try:
        from jarvis.config import ConfigManager
        from jarvis.core.ai_brain import AIBrain

        cfg = ConfigManager()
        brain = AIBrain(cfg)
        provider = cfg.get("ai_provider", "gemini")
        reply = brain.generate_response("Reply with exactly: JARVIS_OK", max_tokens=32)
        if reply and not reply.lower().startswith(("error", "unable", "failed")):
            return ("PASSED", f"provider={provider} responded cleanly ({len(reply)} chars)")
        return ("FAILED", f"provider={provider} returned error/empty response")
    except Exception as exc:
        return ("FAILED", f"Live AI provider probe failed: {exc}")


def main() -> int:
    results: list[tuple[str, str, str]] = []
    plat = detect_windows_platform()
    print(f"J.A.R.V.I.S. 2.6.0 Live Validation Harness — {plat.display_label} | {plat.version} | Python {plat.python_version}")
    print("=" * 92)

    # 1. Automated Unit, Security & ResourceWarning Suite (cross-platform)
    proc = subprocess.run(
        [sys.executable, "-W", "error::ResourceWarning", "-W", "error::SyntaxWarning", "-m", "unittest", "discover", "-s", "tests", "-q"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        tail = [ln for ln in (proc.stderr or proc.stdout).strip().splitlines() if ln.strip()]
        _record(results, "Automated Test Suite (-W error::ResourceWarning)", "PASSED", " | ".join(tail[-2:]))
    else:
        _record(results, "Automated Test Suite (-W error::ResourceWarning)", "FAILED", (proc.stderr or proc.stdout).strip()[-240:])

    # 2. Windows NTFS Junction / Reparse Point & NTFS ACL Hardening (Windows-only)
    if plat.is_windows:
        from jarvis.core.security import SecureFilesystemGuard

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            real_dir = tdp / "real_target"
            real_dir.mkdir()
            junc_dir = tdp / "ntfs_junction"
            mk = subprocess.run(["cmd", "/c", "mklink", "/J", str(junc_dir), str(real_dir)], capture_output=True, text=True)
            if mk.returncode == 0:
                detected = SecureFilesystemGuard.is_symlink_or_reparse_point(junc_dir / "file.txt")
                _record(results, "Windows NTFS Junction / Reparse Point Blocking", "PASSED" if detected else "FAILED", f"detected={detected}")
            else:
                _record(results, "Windows NTFS Junction / Reparse Point Blocking", "NOT TESTED", f"mklink unavailable/denied: {mk.stderr.strip()}")

            cred_probe = tdp / "cred_probe.json"
            cred_probe.write_text("{}", encoding="utf-8")
            st_acl, det_acl = check_windows_icacls_hardening(True, cred_probe=cred_probe)
            _record(results, "Windows NTFS ACL & Inheritance Hardening", st_acl, det_acl)
    else:
        _record(results, "Windows NTFS Junction / Reparse Point Blocking", "NOT TESTED", "Requires Windows 10/11 host")
        _record(results, "Windows NTFS ACL & Inheritance Hardening", "NOT TESTED", "Requires Windows 10/11 host")

    # 3. Windows Credential Manager (strictly genuine keyring.backends.Windows.WinVaultKeyring)
    st, det = check_windows_credential_manager(plat.is_windows)
    _record(results, "Windows Credential Manager (WinVaultKeyring)", st, det)

    # 4. Microphone Device Enumeration & InputStream Open/Close
    st, det = check_microphone_lifecycle(plat.is_windows)
    _record(results, "Live Microphone Detection & InputStream Open/Close", st, det)

    # 5. Live Webcam + MediaPipe Hand-Tracking Readiness
    st, det = check_webcam_and_mediapipe(plat.is_windows)
    _record(results, "Live Webcam & MediaPipe Hands Readiness", st, det)

    # 6. Live Windows GPU OpenGL 3.3 Core GLSL PBR Shader Rendering
    st_gpu, det_gpu = check_windows_gpu_glsl_pbr(plat)
    _record(results, "Live Windows GPU OpenGL 3.3 GLSL PBR Rendering", st_gpu, det_gpu)

    # 7. Live PySide6 MainWindow + 51-GLB HologramArmorDialog Startup & Clean Shutdown (Windows GUI)
    if not plat.is_windows:
        _record(results, "Live PySide6 GUI + 51-GLB Hologram Startup & Clean Shutdown", "NOT TESTED", "Requires Windows 10/11 desktop GUI")
    else:
        try:
            from PySide6.QtCore import QTimer  # type: ignore
            from PySide6.QtWidgets import QApplication  # type: ignore
        except ImportError as exc:
            _record(results, "Live PySide6 GUI + 51-GLB Hologram Startup & Clean Shutdown", "NOT TESTED", f"PySide6 not installed ({exc})")
        else:
            try:
                from jarvis.config import ConfigManager
                from jarvis.ui.main_window import JarvisMainWindow

                with tempfile.TemporaryDirectory() as td:
                    app = QApplication.instance() or QApplication([])
                    cfg = ConfigManager(data_dir=Path(td))
                    win = JarvisMainWindow(config=cfg)
                    win.show()
                    dlg = win._ensure_armor_dialog()
                    glb_loaded = sum(1 for c in dlg.engine.list_components() if c.asset_status == "GLTF_ASSET")
                    QTimer.singleShot(900, win._quit_completely)
                    app.exec()
                    still_alive = [t.name for t in threading.enumerate() if t.is_alive() and t.name.startswith("jarvis-")]
                    _record(
                        results,
                        "Live PySide6 GUI + 51-GLB Hologram Startup & Clean Shutdown",
                        "PASSED" if (not still_alive and glb_loaded == 51) else "FAILED",
                        f"glb_loaded={glb_loaded}/51, lingering_threads={still_alive}",
                    )
            except Exception as exc:
                _record(results, "Live PySide6 GUI + 51-GLB Hologram Startup & Clean Shutdown", "FAILED", f"GUI startup/shutdown failed: {exc}")

    # 8. Live AI Provider Connectivity (opt-in via --check-providers)
    run_provider_probe = "--check-providers" in sys.argv[1:]
    st_ai, det_ai = check_live_ai_providers(run_live_probe=run_provider_probe)
    _record(results, "Live AI Provider API Connectivity", st_ai, det_ai)

    report_md = render_validation_report(plat, results)
    out_md = ROOT / plat.report_filename
    out_md.write_text(report_md, encoding="utf-8")
    passed = sum(1 for _, s, _ in results if s == "PASSED")
    failed = sum(1 for _, s, _ in results if s == "FAILED")
    not_tested = sum(1 for _, s, _ in results if s == "NOT TESTED")
    print("=" * 92)
    print(f"Summary: {passed} PASSED, {failed} FAILED, {not_tested} NOT TESTED -> saved {out_md.name}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

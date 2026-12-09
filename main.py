"""Entry point for the J.A.R.V.I.S. Personal AI Voice Assistant Desktop Application."""

from __future__ import annotations

import faulthandler
import logging
import sys
import traceback
from pathlib import Path

from PySide6.QtWidgets import QApplication

from jarvis.config import ConfigManager
from jarvis.core.security import SecretRedactingLogFilter, StarkSecurityProtocol
from jarvis.ui.main_window import JarvisMainWindow


def _install_crash_handlers() -> None:
    """Capture both Python exceptions and native C++ faults to console + jarvis_crash.log."""
    log_path = Path(__file__).resolve().parent / "jarvis_crash.log"
    try:
        crash_file = open(log_path, "a", encoding="utf-8")
        faulthandler.enable(file=crash_file)
    except Exception:
        pass

    def _excepthook(exc_type, exc_value, exc_tb) -> None:
        raw_tb = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        tb_text = StarkSecurityProtocol().sanitize_outgoing(raw_tb)
        print(tb_text, file=sys.stderr, flush=True)
        try:
            with open(log_path, "a", encoding="utf-8") as fh:
                fh.write("\n--- UNHANDLED EXCEPTION ---\n")
                fh.write(tb_text)
        except Exception:
            pass

    sys.excepthook = _excepthook


def main() -> int:
    _install_crash_handlers()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    redactor = SecretRedactingLogFilter()
    root_logger = logging.getLogger()
    root_logger.addFilter(redactor)
    for h in root_logger.handlers:
        h.addFilter(redactor)
    start_in_tray = any(arg in ("--tray", "--background", "-b") for arg in sys.argv[1:])

    app = QApplication(sys.argv)
    app.setApplicationName("J.A.R.V.I.S.")
    app.setOrganizationName("JARVIS_Personal_AI")
    app.setQuitOnLastWindowClosed(False)

    config = ConfigManager()
    window = JarvisMainWindow(config=config)
    if start_in_tray:
        window.hide_to_tray(notify=False)
    else:
        window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

"""PySide6 app launcher."""

from __future__ import annotations

import ctypes
import platform
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from focusguard.config import load_config
from focusguard.db.repository import FocusRepository
from focusguard.paths import resolve_schema_path
from focusguard.service.engine import FocusGuardEngine
from focusguard.ui.viewmodels.settings_vm import SettingsViewModel
from focusguard.ui.views.login_window import LoginWindow
from focusguard.ui.views.settings_window import SettingsWindow


# Bootstrap and run desktop UI.
def main() -> None:
    """Start the FocusGuard desktop configuration UI."""
    app = QApplication(sys.argv)
    if platform.system().lower() == "windows" and not _is_windows_admin():
        QMessageBox.critical(
            None,
            "Administrator Required",
            "FocusGuard must be started with Administrator privileges.",
        )
        sys.exit(1)

    cfg = load_config()
    schema_path = resolve_schema_path()
    repo = FocusRepository(cfg.db_path, schema_path)
    vm = SettingsViewModel(repo)
    engine = FocusGuardEngine(repo, cfg.loop_seconds)

    main_window: SettingsWindow | None = None

    login = LoginWindow(vm)

    def _open_main(username: str) -> None:
        nonlocal main_window
        main_window = SettingsWindow(vm, engine, username=username)
        main_window.show()

    login.authenticated.connect(_open_main)
    login.show()
    app.exec()


# Detect whether current process has elevated administrator rights on Windows.
def _is_windows_admin() -> bool:
    """Return true when the current Windows process runs as admin."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        return False


if __name__ == "__main__":
    main()

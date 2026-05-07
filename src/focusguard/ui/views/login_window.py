"""Login and first-run account creation window."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QCheckBox,
    QVBoxLayout,
    QWidget,
)

from focusguard.ui.viewmodels.settings_vm import SettingsViewModel


class LoginWindow(QMainWindow):
    """Login gate shown before main app access."""

    authenticated = Signal(str)

    # Construct login window with repository-backed VM.
    def __init__(self, vm: SettingsViewModel) -> None:
        """Create login window for existing or first-run user."""
        super().__init__()
        self.vm = vm
        self.setWindowTitle("FocusGuard Login")
        self.setFixedSize(520, 320)
        self.setStyleSheet(
            "*{font-family:'Inter','Segoe UI';} QWidget{background:#0f0f0f;color:#d6d6d6;} "
            "QLineEdit{background:#181818;border:1px solid rgba(255,255,255,0.12);"
            "border-radius:8px;padding:10px 12px;color:#f1f1f1;min-height:10px; margin-bottom: 10px;} "
            "QPushButton{border-radius:8px;padding:10px 12px;} "
            "QPushButton#primary{background:#6366f1;border:none;color:white;} "
            "QPushButton#ghost{background:transparent;border:1px solid rgba(255,255,255,0.35);color:#e6e6e6;}"
        )

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        heading = QLabel("FocusGuard")
        heading.setStyleSheet("font-size:22px;font-weight:700;color:#f4f4f4;")
        sub = QLabel("Sign in to manage blocking rules and schedules.")
        sub.setStyleSheet("color:#9a9a9a;")
        layout.addWidget(heading)
        layout.addWidget(sub)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.username)
        layout.addWidget(self.password)

        self.confirm = QLineEdit()
        self.confirm.setPlaceholderText("Confirm password (first run only)")
        self.confirm.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.confirm)

        self.show_pw = QCheckBox("Show password")
        self.show_pw.stateChanged.connect(self._toggle_visibility)
        layout.addWidget(self.show_pw)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.primary = QPushButton()
        self.primary.setObjectName("primary")
        self.ghost = QPushButton()
        self.ghost.setObjectName("ghost")
        btn_row.addWidget(self.ghost)
        btn_row.addWidget(self.primary)
        layout.addLayout(btn_row)
        layout.addStretch()

        self.setCentralWidget(root)
        self._refresh_mode()

        self.primary.clicked.connect(self._on_primary)
        self.ghost.clicked.connect(self._refresh_mode)
        self.password.returnPressed.connect(self._on_primary)

    def _toggle_visibility(self) -> None:
        """Toggle visibility of password fields."""
        mode = QLineEdit.EchoMode.Normal if self.show_pw.isChecked() else QLineEdit.EchoMode.Password
        self.password.setEchoMode(mode)
        self.confirm.setEchoMode(mode)

    # Set UI controls for login vs first-run create.
    def _refresh_mode(self) -> None:
        """Update UI for create-account when no user exists."""
        has_user = self.vm.has_user()
        if has_user:
            self.confirm.hide()
            self.show_pw.show()
            self.primary.setText("Login")
            self.ghost.setText("Clear")
        else:
            self.confirm.show()
            self.show_pw.show()
            self.primary.setText("Create Account")
            self.ghost.setText("Clear")

    # Handle login or account creation.
    def _on_primary(self) -> None:
        """Authenticate user or create initial account."""
        user = self.username.text().strip()
        pw = self.password.text()
        if not user or not pw:
            QMessageBox.warning(self, "Login", "Enter username and password.")
            return

        if not self.vm.has_user():
            if pw != self.confirm.text():
                QMessageBox.warning(self, "Create Account", "Passwords do not match.")
                return
            try:
                self.vm.create_user(user, pw)
            except Exception as exc:  # noqa: BLE001
                QMessageBox.critical(self, "Create Account", str(exc))
                return
            QMessageBox.information(self, "Account Created", "Account created. Please login.")
            self.password.clear()
            self.confirm.clear()
            self._refresh_mode()
            self.password.setFocus()
            return

        if self.vm.verify_user(user, pw):
            self.authenticated.emit(user)
            self.close()
            return
        QMessageBox.warning(self, "Login", "Invalid username or password.")


"""Custom-designed FocusGuard dashboard window."""

from __future__ import annotations

import secrets
from pathlib import Path

import psutil
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QCheckBox,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGraphicsBlurEffect,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QDialog,
    QDialogButtonBox,
    QPushButton,
    QStackedWidget,
    QTextEdit,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from focusguard.os_adapters.platform_detector import detect_platform
from focusguard.paths import resolve_logo_path
from focusguard.service.engine import FocusGuardEngine
from focusguard.ui.presets import KEYWORD_PRESETS, SITE_PRESETS
from focusguard.ui.viewmodels.settings_vm import SettingsViewModel

EMPTY_SHIELD_SVG = b"""<svg xmlns='http://www.w3.org/2000/svg' width='72' height='72' viewBox='0 0 24 24' fill='none' stroke='#666' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'><path d='M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z'/></svg>"""


class ProcessPickerDialog(QDialog):
    """Large and resizable process picker dialog."""

    # Build process picker with multi-selection support.
    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize process picker and populate running processes."""
        super().__init__(parent=parent)
        self.setWindowTitle("Pick Running Process")
        self.resize(840, 560)
        self.setMinimumSize(720, 500)
        self.setStyleSheet("QDialog{background:#111;color:#cfcfcf;} QListWidget{background:#171717;border:1px solid rgba(255,255,255,0.08);border-radius:8px;} QPushButton{padding:7px 12px;}")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Select one or more running processes to block."))
        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        seen: set[str] = set()
        for proc in psutil.process_iter(["name"]):
            name = (proc.info.get("name") or "").strip()
            if not name:
                continue
            lowered = name.lower()
            if lowered in seen:
                continue
            seen.add(lowered)
            self.list_widget.addItem(name)
        self.list_widget.sortItems()
        layout.addWidget(self.list_widget)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    # Return selected process names from list.
    def selected_names(self) -> list[str]:
        """Return all process names selected by user."""
        return [i.text() for i in self.list_widget.selectedItems()]


class SettingsWindow(QMainWindow):
    """Frameless styled dashboard with custom tabs and live blocking controls."""

    # Initialize main dashboard and event wiring.
    def __init__(self, vm: SettingsViewModel, engine: FocusGuardEngine, username: str) -> None:
        """Construct main window UI and connect blocking actions."""
        super().__init__()
        self.vm = vm
        self.engine = engine
        self.username = username
        self.current_pat: str | None = None
        self.pat_key_path = Path.home() / ".focusguard_pat_key.txt"
        self.pat_key: str | None = None
        self._drag_origin: QPoint | None = None
        self.blocking_running = False
        self.block_timer = QTimer(self)
        self.block_timer.timeout.connect(self._run_blocking_cycle)

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowTitle("FGuard")
        self.resize(1160, 760)
        self.setMinimumSize(980, 640)
        self.setStyleSheet(self._theme_stylesheet())
        logo_path = resolve_logo_path()
        if logo_path:
            self.setWindowIcon(QIcon(str(logo_path)))

        shell = QWidget()
        shell_layout = QVBoxLayout(shell)
        shell_layout.setContentsMargins(10, 10, 10, 10)
        shell_layout.setSpacing(0)
        surface = QWidget()
        surface.setObjectName("surface")
        blur = QGraphicsBlurEffect()
        blur.setBlurRadius(6.0)
        surface.setGraphicsEffect(blur)
        surface_layout = QVBoxLayout(surface)
        surface_layout.setContentsMargins(0, 0, 0, 0)
        surface_layout.setSpacing(0)
        surface_layout.addWidget(self._build_titlebar())
        surface_layout.addWidget(self._build_body(), 1)
        shell_layout.addWidget(surface)
        self.setCentralWidget(shell)
        self._refresh_all()
        self._set_active_tab("apps")
        self._update_status_badges()
        self._apply_edit_lock()

    # Return stylesheet matching requested visual spec.
    def _theme_stylesheet(self) -> str:
        """Provide full app QSS with custom controls and scrollbars."""
        return """
        * { font-family: "Inter", "Segoe UI"; color: #b7b7b7; }
        QMainWindow, QWidget { background: transparent; }
        QWidget#surface {
            background: rgba(13,13,13,216);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 12px;
        }
        QWidget#titleBar {
            background: transparent;
            border-bottom: 1px solid rgba(255,255,255,0.06);
            min-height: 42px;
            max-height: 42px;
        }
        QLabel#heading { color: #e2e2e2; font-size: 14px; font-weight: 600; }
        QLabel#labelMuted { color: #888; font-size: 12px; }
        QPushButton#windowDot {
            min-width: 12px; max-width: 12px; min-height: 12px; max-height: 12px;
            border-radius: 6px; border: none;
        }
        QPushButton#tabPill {
            border: 1px solid rgba(255,255,255,0.12);
            border-radius: 14px;
            padding: 6px 14px;
            background: transparent;
            color: #888;
            font-size: 12px;
        }
        QPushButton#tabPill[active="true"] {
            background: #e7e7e7;
            color: #161616;
            border: 1px solid rgba(255,255,255,0.6);
        }
        QWidget#innerCard {
            background: #111111;
            border: 1px solid rgba(255,255,255,0.06);
            border-radius: 12px;
        }
        QLineEdit {
            background: #1a1a1a;
            color: #e2e2e2;
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 8px;
            padding: 10px 14px;
        }
        QLineEdit:focus {
            border: 1px solid rgba(99,102,241,0.6);
        }
        QLineEdit[placeholderText] { color: #555; }
        QPushButton#primaryAction {
            background: #6366f1;
            color: #f2f2f2;
            border: none;
            border-radius: 8px;
            padding: 8px 14px;
        }
        QPushButton#primaryAction:hover { background: #4f46e5; }
        QPushButton#ghostAction {
            background: transparent;
            color: #e2e2e2;
            border: 1px solid rgba(255,255,255,0.35);
            border-radius: 8px;
            padding: 8px 14px;
        }
        QPushButton#ghostAction:hover { border: 1px solid rgba(255,255,255,0.58); }
        QListWidget, QTextEdit, QComboBox {
            background: #161616;
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 8px;
            color: #d1d1d1;
        }
        QScrollBar:vertical {
            border: none;
            background: #121212;
            width: 10px;
            margin: 2px;
            border-radius: 5px;
        }
        QScrollBar::handle:vertical {
            background: #3a3a3a;
            min-height: 20px;
            border-radius: 5px;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
        QScrollBar:horizontal {
            border: none;
            background: #121212;
            height: 10px;
            margin: 2px;
            border-radius: 5px;
        }
        QScrollBar::handle:horizontal {
            background: #3a3a3a;
            min-width: 20px;
            border-radius: 5px;
        }
        """

    # Build custom title bar with mac-style window control dots.
    def _build_titlebar(self) -> QWidget:
        """Create draggable titlebar with small circular controls."""
        bar = QWidget(objectName="titleBar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(8)
        close_dot = self._window_dot("#ff5f57", self.close)
        min_dot = self._window_dot("#febc2e", self.showMinimized)
        max_dot = self._window_dot("#28c840", self._toggle_maximize)
        row.addWidget(close_dot)
        row.addWidget(min_dot)
        row.addWidget(max_dot)
        row.addSpacing(8)
        logo = QLabel()
        logo.setFixedSize(20, 20)
        logo_path = resolve_logo_path()
        if logo_path:
            logo.setPixmap(QPixmap(str(logo_path)).scaled(18, 18, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        row.addWidget(logo)
        row.addWidget(QLabel("FGuard", objectName="heading"))
        row.addStretch()
        self.gear_btn = QPushButton()
        self.gear_btn.setObjectName("ghostAction")
        self.gear_btn.setFixedHeight(26)
        self.gear_btn.setFixedWidth(34)
        self.gear_btn.setText("⋮")
        self.gear_btn.clicked.connect(lambda: self._set_active_tab("account"))
        row.addWidget(self.gear_btn)
        bar.mousePressEvent = self._title_mouse_press
        bar.mouseMoveEvent = self._title_mouse_move
        bar.mouseDoubleClickEvent = lambda _evt: self._toggle_maximize()
        return bar

    # Open account settings dialog for password change.
    def _build_account_page(self) -> QWidget:
        """Build account settings page (password change)."""
        page = QWidget()
        wrapper = QVBoxLayout(page)
        wrapper.setContentsMargins(0, 0, 0, 0)
        card = QWidget(objectName="innerCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        layout.addWidget(QLabel(f"Account: {self.username}", objectName="heading"))
        self.acct_current = QLineEdit()
        self.acct_current.setPlaceholderText("Current password")
        self.acct_current.setEchoMode(QLineEdit.EchoMode.Password)
        self.acct_new = QLineEdit()
        self.acct_new.setPlaceholderText("New password")
        self.acct_new.setEchoMode(QLineEdit.EchoMode.Password)
        self.acct_confirm = QLineEdit()
        self.acct_confirm.setPlaceholderText("Confirm new password")
        self.acct_confirm.setEchoMode(QLineEdit.EchoMode.Password)

        self.acct_show = QCheckBox("Show password")
        self.acct_show.stateChanged.connect(self._toggle_account_password_visibility)

        save_btn = QPushButton("Change Password", objectName="primaryAction")
        save_btn.clicked.connect(self._change_password_from_page)

        back_btn = QPushButton("Back", objectName="ghostAction")
        back_btn.clicked.connect(lambda: self._set_active_tab("apps"))

        layout.addWidget(self.acct_current)
        layout.addWidget(self.acct_new)
        layout.addWidget(self.acct_confirm)
        layout.addWidget(self.acct_show)
        layout.addWidget(save_btn)
        layout.addWidget(back_btn)
        wrapper.addWidget(card, 1)
        return page

    def _toggle_account_password_visibility(self) -> None:
        """Toggle password echo modes in account page."""
        mode = (
            QLineEdit.EchoMode.Normal
            if self.acct_show.isChecked()
            else QLineEdit.EchoMode.Password
        )
        self.acct_current.setEchoMode(mode)
        self.acct_new.setEchoMode(mode)
        self.acct_confirm.setEchoMode(mode)

    def _change_password_from_page(self) -> None:
        """Validate and change password from account page."""
        current = self.acct_current.text()
        new_pw = self.acct_new.text()
        confirm = self.acct_confirm.text()
        if not self.vm.verify_user(self.username, current):
            QMessageBox.warning(self, "Account", "Current password is incorrect.")
            return
        if len(new_pw) < 6:
            QMessageBox.warning(self, "Account", "Password must be at least 6 characters.")
            return
        if new_pw != confirm:
            QMessageBox.warning(self, "Account", "Passwords do not match.")
            return
        self.vm.change_password(self.username, new_pw)
        self.acct_current.clear()
        self.acct_new.clear()
        self.acct_confirm.clear()
        QMessageBox.information(self, "Account", "Password updated.")

    # Create a single tiny title control circle button.
    def _window_dot(self, color: str, callback) -> QPushButton:  # type: ignore[no-untyped-def]
        """Build small mac-style dot button for titlebar."""
        dot = QPushButton()
        dot.setObjectName("windowDot")
        dot.setStyleSheet(f"QPushButton#windowDot{{background:{color};}}")
        dot.clicked.connect(callback)
        return dot

    # Build full body including status badges, pills, and content stack.
    def _build_body(self) -> QWidget:
        """Create top status row, tab pills, and tab content."""
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(12)
        layout.addLayout(self._build_status_row())
        layout.addLayout(self._build_tab_pills())
        self.content_stack = QStackedWidget()
        self.apps_page = self._build_rule_page("apps", "Add App", "Pick Running Process")
        self.sites_page = self._build_rule_page("sites", "Add Website", "Pick Presets")
        self.keywords_page = self._build_rule_page("keywords", "Add Keyword", "Pick Presets")
        self.schedule_page = self._build_schedule_page()
        self.account_page = self._build_account_page()
        self.logs_page = self._build_logs_page()
        self.content_stack.addWidget(self.apps_page)
        self.content_stack.addWidget(self.sites_page)
        self.content_stack.addWidget(self.keywords_page)
        self.content_stack.addWidget(self.schedule_page)
        self.content_stack.addWidget(self.account_page)
        self.content_stack.addWidget(self.logs_page)
        layout.addWidget(self.content_stack, 1)
        return body

    # Build status row with platform and service badges + start button.
    def _build_status_row(self) -> QHBoxLayout:
        """Create status badges and blocking toggle control."""
        row = QHBoxLayout()
        self.platform_badge = QLabel(objectName="labelMuted")
        self.service_badge = QLabel(objectName="labelMuted")
        self.platform_badge.setStyleSheet("background:#151515;border:1px solid rgba(255,255,255,0.08);padding:5px 10px;border-radius:999px;font-family:Consolas,monospace;")
        self.service_badge.setStyleSheet("background:#151515;border:1px solid rgba(255,255,255,0.08);padding:5px 10px;border-radius:999px;font-family:Consolas,monospace;")
        self.toggle_block_btn = QPushButton("Start Blocking")
        self.toggle_block_btn.setObjectName("primaryAction")
        self.toggle_block_btn.clicked.connect(self._toggle_blocking)
        row.addWidget(self.platform_badge)
        row.addWidget(self.service_badge)
        row.addStretch()
        row.addWidget(self.toggle_block_btn)
        return row

    # Build center-aligned pill navigation row.
    def _build_tab_pills(self) -> QHBoxLayout:
        """Create pill-based tab switcher with centered layout."""
        row = QHBoxLayout()
        row.addStretch()
        self.tab_buttons: dict[str, QPushButton] = {}
        tabs = [("apps", "Block Apps"), ("sites", "Block Websites"), ("keywords", "Block Keywords"), ("schedule", "Schedule"), ("logs", "Logs")]
        for idx, (key, text) in enumerate(tabs):
            btn = QPushButton(text)
            btn.setObjectName("tabPill")
            btn.clicked.connect(lambda _c=False, k=key: self._set_active_tab(k))
            self.tab_buttons[key] = btn
            row.addWidget(btn)
            if idx < len(tabs) - 1:
                row.addSpacing(8)
        row.addStretch()
        return row

    # Build a generic rule-management page for apps/sites/keywords.
    def _build_rule_page(self, kind: str, primary_label: str, ghost_label: str) -> QWidget:
        """Create one card page with list, input, and inline actions."""
        page = QWidget()
        wrapper = QVBoxLayout(page)
        wrapper.setContentsMargins(0, 0, 0, 0)
        card = QWidget(objectName="innerCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        card_layout.setSpacing(10)
        list_widget = QListWidget()
        input_row = QHBoxLayout()
        input_box = QLineEdit()
        input_box.setPlaceholderText("Type a value and press action...")
        primary = QPushButton(primary_label, objectName="primaryAction")
        ghost = QPushButton(ghost_label, objectName="ghostAction")
        remove_btn = QPushButton("Remove Selected", objectName="ghostAction")
        input_row.addWidget(input_box, 1)
        input_row.addWidget(primary)
        input_row.addWidget(ghost)
        extra_app_btn: QPushButton | None = None
        if kind == "apps":
            extra_app_btn = QPushButton("Select Executable", objectName="ghostAction")
            input_row.addWidget(extra_app_btn)
        input_row.addWidget(remove_btn)
        preset_category = QComboBox()
        preset_list = QListWidget()
        preset_list.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        if kind == "apps":
            preset_category.hide()
            preset_list.hide()
        card_layout.addLayout(input_row)
        empty = self._empty_state_widget("No blocked items yet")
        state_stack = QStackedWidget()
        state_stack.addWidget(empty)
        state_stack.addWidget(list_widget)
        card_layout.addWidget(state_stack, 1)
        card_layout.addWidget(preset_category)
        card_layout.addWidget(preset_list, 1)
        wrapper.addWidget(card, 1)

        setattr(self, f"{kind}_list", list_widget)
        setattr(self, f"{kind}_input", input_box)
        setattr(self, f"{kind}_stack", state_stack)
        setattr(self, f"{kind}_preset_category", preset_category)
        setattr(self, f"{kind}_preset_list", preset_list)
        setattr(self, f"{kind}_primary_btn", primary)
        setattr(self, f"{kind}_ghost_btn", ghost)
        setattr(self, f"{kind}_extra_btn", extra_app_btn)
        setattr(self, f"{kind}_remove_btn", remove_btn)
        return page

    # Build scheduler page with mode-specific controls and rule list.
    def _build_schedule_page(self) -> QWidget:
        """Create schedule page for Everyday, Days, and Date-Time rules."""
        page = QWidget()
        wrapper = QVBoxLayout(page)
        wrapper.setContentsMargins(0, 0, 0, 0)
        card = QWidget(objectName="innerCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        card_layout.setSpacing(10)

        mode_row = QHBoxLayout()
        self.schedule_mode = QComboBox()
        self.schedule_mode.addItems(["Everyday", "Days", "Date-Time"])
        mode_row.addWidget(QLabel("Mode:"))
        mode_row.addWidget(self.schedule_mode)
        mode_row.addStretch()
        card_layout.addLayout(mode_row)

        self.schedule_time_group = QWidget()
        time_layout = QHBoxLayout(self.schedule_time_group)
        time_layout.setContentsMargins(0, 0, 0, 0)
        self.schedule_start_time = QTimeEdit()
        self.schedule_end_time = QTimeEdit()
        self.schedule_start_time.setDisplayFormat("HH:mm")
        self.schedule_end_time.setDisplayFormat("HH:mm")
        time_layout.addWidget(QLabel("Start:"))
        time_layout.addWidget(self.schedule_start_time)
        time_layout.addWidget(QLabel("End:"))
        time_layout.addWidget(self.schedule_end_time)
        time_layout.addStretch()
        card_layout.addWidget(self.schedule_time_group)

        self.schedule_days_group = QWidget()
        days_layout = QGridLayout(self.schedule_days_group)
        days_layout.setContentsMargins(0, 0, 0, 0)
        self.day_checks: list[QCheckBox] = []
        for idx, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            cb = QCheckBox(name)
            self.day_checks.append(cb)
            days_layout.addWidget(cb, idx // 4, idx % 4)
        card_layout.addWidget(self.schedule_days_group)

        self.schedule_datetime_group = QWidget()
        datetime_layout = QHBoxLayout(self.schedule_datetime_group)
        datetime_layout.setContentsMargins(0, 0, 0, 0)
        self.schedule_start_dt = QDateTimeEdit()
        self.schedule_end_dt = QDateTimeEdit()
        self.schedule_start_dt.setCalendarPopup(True)
        self.schedule_end_dt.setCalendarPopup(True)
        self.schedule_start_dt.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.schedule_end_dt.setDisplayFormat("yyyy-MM-dd HH:mm")
        datetime_layout.addWidget(QLabel("From:"))
        datetime_layout.addWidget(self.schedule_start_dt)
        datetime_layout.addWidget(QLabel("To:"))
        datetime_layout.addWidget(self.schedule_end_dt)
        card_layout.addWidget(self.schedule_datetime_group)

        btn_row = QHBoxLayout()
        self.schedule_add_btn = QPushButton("Add Schedule", objectName="primaryAction")
        self.schedule_remove_btn = QPushButton("Remove Selected", objectName="ghostAction")
        btn_row.addWidget(self.schedule_add_btn)
        btn_row.addWidget(self.schedule_remove_btn)
        btn_row.addStretch()
        card_layout.addLayout(btn_row)

        self.schedule_list = QListWidget()
        card_layout.addWidget(self.schedule_list, 1)
        wrapper.addWidget(card, 1)
        return page

    # Build logs page card.
    def _build_logs_page(self) -> QWidget:
        """Create logs card view with refresh action."""
        page = QWidget()
        wrapper = QVBoxLayout(page)
        wrapper.setContentsMargins(0, 0, 0, 0)
        card = QWidget(objectName="innerCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        self.logs_text = QTextEdit()
        self.logs_text.setReadOnly(True)
        refresh = QPushButton("Refresh Logs", objectName="ghostAction")
        refresh.clicked.connect(self._refresh_logs)
        card_layout.addWidget(self.logs_text, 1)
        card_layout.addWidget(refresh)
        wrapper.addWidget(card, 1)
        return page

    # Create centered empty-state widget with shield SVG icon and subtitle.
    def _empty_state_widget(self, subtitle: str) -> QWidget:
        """Build empty-state section for zero items."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addStretch()
        icon = QSvgWidget()
        icon.load(EMPTY_SHIELD_SVG)
        icon.setFixedSize(72, 72)
        label = QLabel(subtitle, objectName="labelMuted")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(label)
        layout.addStretch()
        return widget

    # Activate selected tab and refresh relevant content.
    def _set_active_tab(self, key: str) -> None:
        """Switch active tab button state and page index."""
        indexes = {"apps": 0, "sites": 1, "keywords": 2, "schedule": 3, "account": 4, "logs": 5}
        for name, button in self.tab_buttons.items():
            button.setProperty("active", "true" if name == key else "false")
            button.style().unpolish(button)
            button.style().polish(button)
        self.content_stack.setCurrentIndex(indexes[key])

    # Toggle start/stop of continuous blocking timer.
    def _toggle_blocking(self) -> None:
        """Start or stop background blocking cycles from UI."""
        if self.blocking_running:
            token, ok = QInputDialog.getText(self, "Stop Blocking", "Enter PAT key to stop:")
            if not ok:
                return
            entered = token.strip()
            # Robust: accept in-memory PAT for this session OR DB-hash match.
            if not ((self.current_pat and entered == self.current_pat) or self.vm.verify_pat(entered)):
                QMessageBox.warning(self, "Invalid Key", "Incorrect PAT key. Blocking remains active.")
                return
            self.block_timer.stop()
            self.blocking_running = False
            self.vm.clear_pat()
            self.current_pat = None
            self.toggle_block_btn.setText("Start Blocking")
        else:
            pat = secrets.token_urlsafe(18)
            self.vm.set_pat(pat)
            self.current_pat = pat
            self._show_pat_dialog(pat)
            self._run_blocking_cycle()
            self.block_timer.start(max(5, self.engine.loop_seconds) * 1000)
            self.blocking_running = True
            self.toggle_block_btn.setText("Stop Blocking")
        self._update_status_badges()
        self._apply_edit_lock()

    def _show_pat_dialog(self, pat: str) -> None:
        """Show PAT with copy/export controls."""
        dlg = QDialog(self)
        dlg.setWindowTitle("PAT Key")
        dlg.setStyleSheet("QDialog{background:#111;color:#ddd;} QLineEdit{background:#1a1a1a;color:#fff;border:1px solid rgba(255,255,255,0.12);border-radius:8px;padding:10px 12px;}")
        layout = QVBoxLayout(dlg)
        layout.addWidget(QLabel("Save this PAT key. You will need it to stop blocking."))
        box = QLineEdit()
        box.setReadOnly(True)
        box.setText(pat)
        layout.addWidget(box)

        btn_row = QHBoxLayout()
        copy_btn = QPushButton("Copy", objectName="ghostAction")
        export_btn = QPushButton("Export", objectName="ghostAction")
        copy_btn.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_DialogSaveButton))
        export_btn.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_DialogOpenButton))
        btn_row.addWidget(copy_btn)
        btn_row.addWidget(export_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        ok_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        ok_box.accepted.connect(dlg.accept)
        layout.addWidget(ok_box)

        def _copy() -> None:
            from PySide6.QtWidgets import QApplication

            QApplication.clipboard().setText(pat)
            QMessageBox.information(self, "PAT", "PAT copied to clipboard.")

        def _export() -> None:
            file_path, _ = QFileDialog.getSaveFileName(self, "Export PAT", str(Path.home() / "focusguard_pat.txt"), "Text (*.txt)")
            if file_path:
                Path(file_path).write_text(pat, encoding="utf-8")
                QMessageBox.information(self, "PAT", f"PAT exported to:\n{file_path}")

        copy_btn.clicked.connect(_copy)
        export_btn.clicked.connect(_export)
        dlg.exec()

    # Run one blocking cycle and show errors if any.
    def _run_blocking_cycle(self) -> None:
        """Execute one enforcement cycle from the engine."""
        try:
            self._save_apps()
            self._save_sites()
            self._save_keywords()
            self._save_schedules_from_list()
            self.engine.run_once()
            self._refresh_logs()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Blocking Error", str(exc))
            self.block_timer.stop()
            self.blocking_running = False
            self.toggle_block_btn.setText("Start Blocking")
            self._update_status_badges()

    # Update platform and service badges with colored status dots.
    def _update_status_badges(self) -> None:
        """Render status badges using requested style."""
        platform_name = detect_platform()
        state = "running" if self.blocking_running else "stopped"
        dot = "●"
        color = "#3ddc84" if self.blocking_running else "#ff5f57"
        self.platform_badge.setText(f"Platform: {platform_name}")
        self.service_badge.setText(f"Service: <span style='color:{color}'>{dot}</span> {state}")

    # Handle titlebar drag start.
    def _title_mouse_press(self, event) -> None:  # type: ignore[no-untyped-def]
        """Capture drag origin for moving frameless window."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_origin = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    # Handle titlebar drag movement.
    def _title_mouse_move(self, event) -> None:  # type: ignore[no-untyped-def]
        """Move frameless window while dragging titlebar."""
        if self._drag_origin and event.buttons() & Qt.MouseButton.LeftButton and not self.isMaximized():
            self.move(event.globalPosition().toPoint() - self._drag_origin)

    # Toggle maximize state for frameless window.
    def _toggle_maximize(self) -> None:
        """Toggle between maximized and normal window states."""
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    # Insert unique string into a target list widget.
    def _append_unique(self, widget: QListWidget, value: str) -> None:
        """Add item once using case-insensitive uniqueness check."""
        text = value.strip()
        if not text:
            return
        current = {widget.item(i).text().lower() for i in range(widget.count())}
        if text.lower() not in current:
            widget.addItem(QListWidgetItem(text))

    # Remove selected items from provided list widget.
    def _remove_selected(self, widget: QListWidget) -> None:
        """Delete all currently selected rows."""
        for item in widget.selectedItems():
            widget.takeItem(widget.row(item))

    # Persist app list to repository.
    def _save_apps(self) -> None:
        """Save app list to storage."""
        payload = "\n".join(self.apps_list.item(i).text() for i in range(self.apps_list.count()))
        self.vm.save_apps_text(payload)

    # Persist site list to repository.
    def _save_sites(self) -> None:
        """Save site list to storage."""
        payload = "\n".join(self.sites_list.item(i).text() for i in range(self.sites_list.count()))
        self.vm.save_sites_text(payload)

    # Persist keyword list to repository.
    def _save_keywords(self) -> None:
        """Save keyword list to storage."""
        payload = "\n".join(self.keywords_list.item(i).text() for i in range(self.keywords_list.count()))
        self.vm.save_keywords_text(payload)

    # Refresh logs panel content.
    def _refresh_logs(self) -> None:
        """Load latest logs from storage."""
        self.logs_text.setPlainText(self.vm.get_logs_text())

    # Wire all dynamic page handlers.
    def _wire_handlers(self) -> None:
        """Connect buttons and selectors to app actions."""
        self.apps_primary_btn.clicked.connect(lambda: self._append_unique(self.apps_list, self.apps_input.text()))
        self.apps_primary_btn.clicked.connect(lambda: self.apps_input.clear())
        self.apps_primary_btn.clicked.connect(self._update_empty_states)
        self.apps_ghost_btn.clicked.connect(self._pick_running_processes)
        if self.apps_extra_btn:
            self.apps_extra_btn.clicked.connect(self._pick_executable)
        self.apps_remove_btn.clicked.connect(lambda: self._remove_selected(self.apps_list))
        self.apps_remove_btn.clicked.connect(self._update_empty_states)

        self.sites_primary_btn.clicked.connect(lambda: self._append_unique(self.sites_list, self.sites_input.text().lower()))
        self.sites_primary_btn.clicked.connect(lambda: self.sites_input.clear())
        self.sites_primary_btn.clicked.connect(self._update_empty_states)
        self.sites_ghost_btn.clicked.connect(self._add_selected_site_presets)
        self.sites_remove_btn.clicked.connect(lambda: self._remove_selected(self.sites_list))
        self.sites_remove_btn.clicked.connect(self._update_empty_states)
        self.sites_preset_category.addItems(SITE_PRESETS.keys())
        self.sites_preset_category.currentTextChanged.connect(self._refresh_site_presets)

        self.keywords_primary_btn.clicked.connect(lambda: self._append_unique(self.keywords_list, self.keywords_input.text().lower()))
        self.keywords_primary_btn.clicked.connect(lambda: self.keywords_input.clear())
        self.keywords_primary_btn.clicked.connect(self._update_empty_states)
        self.keywords_ghost_btn.clicked.connect(self._add_selected_keyword_presets)
        self.keywords_remove_btn.clicked.connect(lambda: self._remove_selected(self.keywords_list))
        self.keywords_remove_btn.clicked.connect(self._update_empty_states)
        self.keywords_preset_category.addItems(KEYWORD_PRESETS.keys())
        self.keywords_preset_category.currentTextChanged.connect(self._refresh_keyword_presets)

        self.schedule_mode.currentTextChanged.connect(self._refresh_schedule_mode)
        self.schedule_add_btn.clicked.connect(self._add_schedule_rule)
        self.schedule_remove_btn.clicked.connect(lambda: self._remove_selected(self.schedule_list))
        self.schedule_remove_btn.clicked.connect(self._save_schedules_from_list)
        self.schedule_remove_btn.clicked.connect(self._refresh_schedule_mode)

        self._refresh_site_presets()
        self._refresh_keyword_presets()
        self._refresh_schedule_mode()

    # Open process picker and append selected process names.
    def _pick_running_processes(self) -> None:
        """Pick processes from system process list."""
        dialog = ProcessPickerDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            for name in dialog.selected_names():
                self._append_unique(self.apps_list, name)
            self._update_empty_states()

    # Add selected site presets into websites list.
    def _add_selected_site_presets(self) -> None:
        """Append selected preset domains to site list."""
        for item in self.sites_preset_list.selectedItems():
            self._append_unique(self.sites_list, item.text())
        self._update_empty_states()

    # Add selected keyword presets into keyword list.
    def _add_selected_keyword_presets(self) -> None:
        """Append selected preset keywords to keyword list."""
        for item in self.keywords_preset_list.selectedItems():
            self._append_unique(self.keywords_list, item.text())
        self._update_empty_states()

    # Refresh visible site preset options based on category.
    def _refresh_site_presets(self) -> None:
        """Reload site presets for selected category."""
        self.sites_preset_list.clear()
        for domain in SITE_PRESETS[self.sites_preset_category.currentText()]:
            self.sites_preset_list.addItem(domain)

    # Refresh visible keyword preset options based on category.
    def _refresh_keyword_presets(self) -> None:
        """Reload keyword presets for selected category."""
        self.keywords_preset_list.clear()
        for keyword in KEYWORD_PRESETS[self.keywords_preset_category.currentText()]:
            self.keywords_preset_list.addItem(keyword)

    # Populate all list widgets from stored values.
    def _refresh_all(self) -> None:
        """Load all blocked entries and wire handlers after UI creation."""
        for name in self.vm.get_apps_text().splitlines():
            self._append_unique(self.apps_list, name)
        for domain in self.vm.get_sites_text().splitlines():
            self._append_unique(self.sites_list, domain)
        for keyword in self.vm.get_keywords_text().splitlines():
            self._append_unique(self.keywords_list, keyword)
        self._refresh_schedules()
        self._refresh_logs()
        self._wire_handlers()
        self._update_empty_states()

    # Prompt executable picker and add filename to app list.
    def _pick_executable(self) -> None:
        """Select executable file path and append basename."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Executable", str(Path.home()), "Executables (*.exe *.app *.bin);;All Files (*)"
        )
        if file_path:
            self._append_unique(self.apps_list, Path(file_path).name)
            self._update_empty_states()

    # Toggle empty-state cards based on list contents.
    def _update_empty_states(self) -> None:
        """Show empty-state card when list has no entries."""
        self.apps_stack.setCurrentIndex(1 if self.apps_list.count() > 0 else 0)
        self.sites_stack.setCurrentIndex(1 if self.sites_list.count() > 0 else 0)
        self.keywords_stack.setCurrentIndex(1 if self.keywords_list.count() > 0 else 0)

    # Hide to tray-like background behavior when close is pressed.
    def closeEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        """Keep app running in background when user closes window."""
        self.hide()
        event.ignore()

    # Show or hide scheduler controls based on selected mode.
    def _refresh_schedule_mode(self) -> None:
        """Update visible scheduler controls for selected mode."""
        mode = self.schedule_mode.currentText()
        self.schedule_time_group.setVisible(mode in {"Everyday", "Days"})
        self.schedule_days_group.setVisible(mode == "Days")
        self.schedule_datetime_group.setVisible(mode == "Date-Time")

    # Add one scheduler rule row based on current form mode and values.
    def _add_schedule_rule(self) -> None:
        """Append schedule rule to list and persist all rules."""
        mode = self.schedule_mode.currentText()
        if mode == "Everyday":
            value = (
                f"everyday|{self.schedule_start_time.time().toString('HH:mm')}"
                f"|{self.schedule_end_time.time().toString('HH:mm')}"
            )
        elif mode == "Days":
            days = [str(idx) for idx, cb in enumerate(self.day_checks) if cb.isChecked()]
            if not days:
                QMessageBox.warning(self, "Schedule", "Select at least one day for Days mode.")
                return
            value = (
                f"days|{','.join(days)}|{self.schedule_start_time.time().toString('HH:mm')}"
                f"|{self.schedule_end_time.time().toString('HH:mm')}"
            )
        else:
            start_dt = self.schedule_start_dt.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            end_dt = self.schedule_end_dt.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            value = f"datetime|{start_dt}|{end_dt}"
        self._append_unique(self.schedule_list, value)
        self._save_schedules_from_list()

    # Convert list rows to repository rule payload and persist.
    def _save_schedules_from_list(self) -> None:
        """Save current scheduler list into repository-backed rules."""
        rules: list[dict[str, str | None]] = []
        for idx in range(self.schedule_list.count()):
            row = self.schedule_list.item(idx).text().strip()
            if not row:
                continue
            parts = row.split("|")
            kind = parts[0].lower()
            if kind == "everyday" and len(parts) == 3:
                rules.append(
                    {
                        "rule_type": "everyday",
                        "days_csv": None,
                        "start_time": parts[1],
                        "end_time": parts[2],
                        "start_datetime": None,
                        "end_datetime": None,
                    }
                )
            elif kind == "days" and len(parts) == 4:
                rules.append(
                    {
                        "rule_type": "days",
                        "days_csv": parts[1],
                        "start_time": parts[2],
                        "end_time": parts[3],
                        "start_datetime": None,
                        "end_datetime": None,
                    }
                )
            elif kind == "datetime" and len(parts) == 3:
                rules.append(
                    {
                        "rule_type": "datetime",
                        "days_csv": None,
                        "start_time": None,
                        "end_time": None,
                        "start_datetime": parts[1],
                        "end_datetime": parts[2],
                    }
                )
        self.vm.save_block_schedule_rules(rules)

    # Load scheduler rules from repository into the scheduler list.
    def _refresh_schedules(self) -> None:
        """Populate schedule rows from saved scheduler rules."""
        self.schedule_list.clear()
        for rule in self.vm.get_block_schedule_rules():
            kind = (rule.get("rule_type") or "").lower()
            if kind == "everyday":
                self._append_unique(
                    self.schedule_list,
                    f"everyday|{rule.get('start_time') or '00:00'}|{rule.get('end_time') or '23:59'}",
                )
            elif kind == "days":
                self._append_unique(
                    self.schedule_list,
                    f"days|{rule.get('days_csv') or ''}|{rule.get('start_time') or '00:00'}|{rule.get('end_time') or '23:59'}",
                )
            elif kind == "datetime":
                self._append_unique(
                    self.schedule_list,
                    f"datetime|{rule.get('start_datetime') or ''}|{rule.get('end_datetime') or ''}",
                )

    # Apply edit lock when service is running.
    def _apply_edit_lock(self) -> None:
        """Enable/disable editing controls based on service running state."""
        locked = self.blocking_running
        for name in ("apps", "sites", "keywords"):
            getattr(self, f"{name}_input").setEnabled(not locked)
            getattr(self, f"{name}_primary_btn").setEnabled(not locked)
            getattr(self, f"{name}_ghost_btn").setEnabled(not locked)
            extra = getattr(self, f"{name}_extra_btn", None)
            if extra:
                extra.setEnabled(not locked)
            getattr(self, f"{name}_remove_btn").setEnabled(not locked)
            getattr(self, f"{name}_list").setEnabled(not locked)
            if name in {"sites", "keywords"}:
                getattr(self, f"{name}_preset_category").setEnabled(not locked)
                getattr(self, f"{name}_preset_list").setEnabled(not locked)

        self.schedule_mode.setEnabled(not locked)
        self.schedule_add_btn.setEnabled(not locked)
        self.schedule_remove_btn.setEnabled(not locked)
        self.schedule_list.setEnabled(not locked)
        self.schedule_start_time.setEnabled(not locked)
        self.schedule_end_time.setEnabled(not locked)
        self.schedule_start_dt.setEnabled(not locked)
        self.schedule_end_dt.setEnabled(not locked)
        for cb in self.day_checks:
            cb.setEnabled(not locked)

"""Main application window with stacked navigation."""

from __future__ import annotations

from PyQt6.QtWidgets import QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from controller import Controller
from views.chat_widget import ChatWidget
from views.create_kb_widget import CreateKbWidget
from views.dashboard_widget import DashboardWidget
from views.manage_kb_widget import ManageKbWidget

SCREEN_DASHBOARD = 0
SCREEN_CREATE_KB = 1
SCREEN_MANAGE_KB = 2
SCREEN_CHAT = 3


class MainWindow(QMainWindow):
    def __init__(self, controller: Controller) -> None:
        super().__init__()
        self.controller = controller
        self.setWindowTitle("UX Research Knowledge Assistant")
        self.resize(1100, 720)
        self._build_ui()
        self._connect_signals()
        self.show_dashboard()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.dashboard = DashboardWidget(self.controller)
        self.create_kb = CreateKbWidget(self.controller)
        self.manage_kb = ManageKbWidget(self.controller)
        self.chat = ChatWidget(self.controller)

        self.stack.addWidget(self.dashboard)
        self.stack.addWidget(self.create_kb)
        self.stack.addWidget(self.manage_kb)
        self.stack.addWidget(self.chat)

    def _connect_signals(self) -> None:
        self.dashboard.create_requested.connect(self.show_create_kb)
        self.dashboard.manage_requested.connect(self.show_manage_kb)
        self.dashboard.chat_requested.connect(self.show_chat)

        self.create_kb.created.connect(self._on_kb_created)
        self.create_kb.cancelled.connect(self.show_dashboard)

        self.manage_kb.back_requested.connect(self.show_dashboard)
        self.chat.back_requested.connect(self.show_dashboard)

    def show_dashboard(self) -> None:
        self.dashboard.refresh()
        self.stack.setCurrentIndex(SCREEN_DASHBOARD)

    def show_create_kb(self) -> None:
        self.create_kb.reset_form()
        self.stack.setCurrentIndex(SCREEN_CREATE_KB)

    def show_manage_kb(self, kb_id: str) -> None:
        self.manage_kb.load_kb(kb_id)
        self.stack.setCurrentIndex(SCREEN_MANAGE_KB)

    def show_chat(self, kb_id: str) -> None:
        self.chat.load_kb(kb_id)
        self.stack.setCurrentIndex(SCREEN_CHAT)

    def _on_kb_created(self, _kb_id: str) -> None:
        self.show_dashboard()

    def closeEvent(self, event) -> None:
        self.controller.shutdown()
        super().closeEvent(event)

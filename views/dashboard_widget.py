"""Dashboard screen listing all knowledge bases."""

from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from controller import Controller


class KnowledgeBaseCard(QFrame):
    manage_clicked = pyqtSignal(str)
    chat_clicked = pyqtSignal(str)
    delete_clicked = pyqtSignal(str)

    def __init__(self, kb: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.kb_id = kb["id"]
        self.setObjectName("kbCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        title = QLabel(kb["name"])
        title.setObjectName("cardTitle")
        title.setWordWrap(True)
        layout.addWidget(title)

        description = kb.get("description") or "No description"
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setObjectName("cardDescription")
        layout.addWidget(desc_label)

        created = kb.get("created_at", "")
        meta = QLabel(
            f"Documents: {kb.get('document_count', 0)}  |  Created: {self._format_date(created)}"
        )
        meta.setObjectName("cardMeta")
        layout.addWidget(meta)

        buttons = QHBoxLayout()
        manage_btn = QPushButton("Manage Files")
        manage_btn.clicked.connect(lambda: self.manage_clicked.emit(self.kb_id))
        chat_btn = QPushButton("Ask Questions")
        chat_btn.setObjectName("primaryButton")
        chat_btn.clicked.connect(lambda: self.chat_clicked.emit(self.kb_id))
        delete_btn = QPushButton("Delete")
        delete_btn.setObjectName("dangerButton")
        delete_btn.clicked.connect(lambda: self.delete_clicked.emit(self.kb_id))

        buttons.addWidget(manage_btn)
        buttons.addWidget(chat_btn)
        buttons.addStretch()
        buttons.addWidget(delete_btn)
        layout.addLayout(buttons)

    @staticmethod
    def _format_date(value: str) -> str:
        if not value:
            return "Unknown"
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            return value[:10] if len(value) >= 10 else value


class DashboardWidget(QWidget):
    create_requested = pyqtSignal()
    manage_requested = pyqtSignal(str)
    chat_requested = pyqtSignal(str)

    def __init__(self, controller: Controller, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._cards_layout: QVBoxLayout | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel("Knowledge Bases")
        title.setObjectName("screenTitle")
        header.addWidget(title)
        header.addStretch()

        create_btn = QPushButton("Create New")
        create_btn.setObjectName("primaryButton")
        create_btn.clicked.connect(self.create_requested.emit)
        header.addWidget(create_btn)
        root.addLayout(header)

        subtitle = QLabel("Create knowledge bases from PDFs and ask questions with local AI.")
        subtitle.setObjectName("screenSubtitle")
        root.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        self._cards_layout = QVBoxLayout(container)
        self._cards_layout.setSpacing(12)
        self._cards_layout.addStretch()

        scroll.setWidget(container)
        root.addWidget(scroll, stretch=1)

    def refresh(self) -> None:
        assert self._cards_layout is not None
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        knowledge_bases = self.controller.get_all_knowledge_bases()
        if not knowledge_bases:
            empty = QLabel("No knowledge bases yet. Click Create New to get started.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setObjectName("emptyState")
            self._cards_layout.addWidget(empty)
        else:
            for kb in knowledge_bases:
                card = KnowledgeBaseCard(kb)
                card.manage_clicked.connect(self.manage_requested.emit)
                card.chat_clicked.connect(self.chat_requested.emit)
                card.delete_clicked.connect(self._confirm_delete)
                self._cards_layout.addWidget(card)

        self._cards_layout.addStretch()

    def _confirm_delete(self, kb_id: str) -> None:
        kb = self.controller.get_knowledge_base(kb_id)
        if not kb:
            return

        reply = QMessageBox.question(
            self,
            "Delete Knowledge Base",
            f"Delete '{kb['name']}' and all its documents?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.controller.delete_knowledge_base(kb_id)
            self.refresh()

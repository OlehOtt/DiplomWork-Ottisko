"""Create / edit knowledge base form."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from controller import Controller


class CreateKbWidget(QWidget):
    created = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, controller: Controller, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        title = QLabel("Create Knowledge Base")
        title.setObjectName("screenTitle")
        root.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g. User Research Interviews 2024")
        form.addRow("Name *", self.name_input)

        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText("Optional description")
        self.description_input.setMaximumHeight(120)
        form.addRow("Description", self.description_input)

        root.addLayout(form)

        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.cancelled.emit)
        buttons.addWidget(cancel_btn)

        save_btn = QPushButton("Create")
        save_btn.setObjectName("primaryButton")
        save_btn.clicked.connect(self._submit)
        buttons.addWidget(save_btn)

        root.addLayout(buttons)
        root.addStretch()

    def reset_form(self) -> None:
        self.name_input.clear()
        self.description_input.clear()
        self.name_input.setFocus()

    def _submit(self) -> None:
        name = self.name_input.text().strip()
        description = self.description_input.toPlainText().strip()

        if not name:
            QMessageBox.warning(self, "Validation", "Name is required.")
            return

        try:
            kb_id = self.controller.create_knowledge_base(name, description)
            self.created.emit(kb_id)
            self.reset_form()
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))

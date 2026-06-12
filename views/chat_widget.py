"""Chat / Q&A screen for a selected knowledge base."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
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
from workers import AskWorker


class ChatWidget(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, controller: Controller, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.kb_id: str | None = None
        self._ask_worker: AskWorker | None = None
        self._current_answer_start: int | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        header = QHBoxLayout()
        back_btn = QPushButton("Back")
        back_btn.clicked.connect(self.back_requested.emit)
        header.addWidget(back_btn)

        self.title_label = QLabel("Ask Questions")
        self.title_label.setObjectName("screenTitle")
        header.addWidget(self.title_label)
        header.addStretch()

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        header.addWidget(self.status_label)
        root.addLayout(header)

        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setPlaceholderText("Conversation will appear here...")
        root.addWidget(self.chat_history, stretch=1)

        input_row = QHBoxLayout()
        self.question_input = QLineEdit()
        self.question_input.setPlaceholderText("Ask a question about your documents...")
        self.question_input.returnPressed.connect(self._send_question)
        input_row.addWidget(self.question_input)

        self.send_btn = QPushButton("Send")
        self.send_btn.setObjectName("primaryButton")
        self.send_btn.clicked.connect(self._send_question)
        input_row.addWidget(self.send_btn)
        root.addLayout(input_row)

    def load_kb(self, kb_id: str) -> None:
        self.kb_id = kb_id
        kb = self.controller.get_knowledge_base(kb_id)
        if kb:
            self.title_label.setText(f"Ask Questions — {kb['name']}")
        self.chat_history.clear()
        self._update_ollama_status()

    def _update_ollama_status(self) -> None:
        if self.controller.is_ollama_available():
            self.status_label.setText("Ollama: connected")
            self.status_label.setStyleSheet("color: #2e7d32;")
        else:
            self.status_label.setText("Ollama: offline")
            self.status_label.setStyleSheet("color: #c62828;")

    def _send_question(self) -> None:
        if not self.kb_id:
            return

        question = self.question_input.text().strip()
        if not question:
            return

        if self._ask_worker and self._ask_worker.isRunning():
            return

        if not self.controller.is_ollama_available():
            QMessageBox.warning(
                self,
                "Ollama Not Available",
                "Ollama is not running.\n\n"
                "1. Install Ollama from https://ollama.com\n"
                "2. Start the Ollama service\n"
                "3. Run: ollama pull phi3:mini",
            )
            return

        self.question_input.clear()
        self._append_message("You", question)
        self._begin_assistant_message()

        self.send_btn.setEnabled(False)
        self.question_input.setEnabled(False)

        self._ask_worker = AskWorker(self.controller, self.kb_id, question)
        self._ask_worker.token.connect(self._append_token)
        self._ask_worker.finished_ok.connect(self._on_answer_finished)
        self._ask_worker.failed.connect(self._on_answer_failed)
        self._ask_worker.start()

    def _append_message(self, speaker: str, text: str) -> None:
        self.chat_history.append(f"<b>{speaker}:</b> {self._escape_html(text)}<br>")
        self._scroll_to_bottom()

    def _begin_assistant_message(self) -> None:
        self.chat_history.append("<b>Assistant:</b> ")
        cursor = self.chat_history.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self._current_answer_start = cursor.position()

    def _append_token(self, token: str) -> None:
        cursor = self.chat_history.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(token)
        self._scroll_to_bottom()

    def _on_answer_finished(self) -> None:
        self.chat_history.append("<br>")
        self.send_btn.setEnabled(True)
        self.question_input.setEnabled(True)
        self.question_input.setFocus()
        self._current_answer_start = None

    def _on_answer_failed(self, message: str) -> None:
        if self._current_answer_start is not None:
            cursor = self.chat_history.textCursor()
            cursor.setPosition(self._current_answer_start)
            cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()

        self._append_message("System", message)
        self.send_btn.setEnabled(True)
        self.question_input.setEnabled(True)
        self._update_ollama_status()

    def _scroll_to_bottom(self) -> None:
        scrollbar = self.chat_history.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    @staticmethod
    def _escape_html(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
        )

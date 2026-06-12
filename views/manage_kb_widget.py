"""Knowledge base document management screen."""

from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from controller import Controller
from workers import UploadWorker


class DropUploadFrame(QFrame):
    files_dropped = pyqtSignal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setObjectName("dropZone")
        self.setMinimumHeight(220)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel("Drop PDF files here")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setObjectName("dropTitle")
        layout.addWidget(icon)

        hint = QLabel("or click Upload PDF below")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setObjectName("dropHint")
        layout.addWidget(hint)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith(".pdf"):
                paths.append(path)
        if paths:
            self.files_dropped.emit(paths)
        event.acceptProposedAction()


class ManageKbWidget(QWidget):
    back_requested = pyqtSignal()

    def __init__(self, controller: Controller, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.kb_id: str | None = None
        self._upload_worker: UploadWorker | None = None
        self._progress: QProgressDialog | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        header = QHBoxLayout()
        back_btn = QPushButton("Back")
        back_btn.clicked.connect(self.back_requested.emit)
        header.addWidget(back_btn)

        self.title_label = QLabel("Manage Knowledge Base")
        self.title_label.setObjectName("screenTitle")
        header.addWidget(self.title_label)
        header.addStretch()
        root.addLayout(header)

        self.description_label = QLabel("")
        self.description_label.setWordWrap(True)
        self.description_label.setObjectName("screenSubtitle")
        root.addWidget(self.description_label)

        content = QHBoxLayout()
        content.setSpacing(16)

        left = QVBoxLayout()
        left.addWidget(QLabel("Uploaded Documents"))

        self.documents_table = QTableWidget(0, 3)
        self.documents_table.setHorizontalHeaderLabels(["Filename", "Upload Date", ""])
        self.documents_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.documents_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.documents_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.documents_table.verticalHeader().setVisible(False)
        self.documents_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.documents_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        left.addWidget(self.documents_table)
        content.addLayout(left, stretch=1)

        right = QVBoxLayout()
        self.drop_zone = DropUploadFrame()
        self.drop_zone.files_dropped.connect(self._upload_files)
        right.addWidget(self.drop_zone)

        upload_btn = QPushButton("Upload PDF")
        upload_btn.setObjectName("primaryButton")
        upload_btn.clicked.connect(self._choose_files)
        right.addWidget(upload_btn)
        content.addLayout(right, stretch=1)

        root.addLayout(content, stretch=1)

    def load_kb(self, kb_id: str) -> None:
        self.kb_id = kb_id
        kb = self.controller.get_knowledge_base(kb_id)
        if not kb:
            return
        self.title_label.setText(kb["name"])
        self.description_label.setText(kb.get("description") or "No description")
        self.refresh_documents()

    def refresh_documents(self) -> None:
        if not self.kb_id:
            return

        documents = self.controller.get_documents(self.kb_id)
        self.documents_table.setRowCount(len(documents))

        for row, doc in enumerate(documents):
            filename_item = QTableWidgetItem(doc["filename"])
            date_item = QTableWidgetItem(self._format_date(doc.get("upload_date", "")))
            self.documents_table.setItem(row, 0, filename_item)
            self.documents_table.setItem(row, 1, date_item)

            delete_btn = QPushButton("Delete")
            delete_btn.setObjectName("dangerButton")
            delete_btn.clicked.connect(lambda _checked=False, doc_id=doc["id"]: self._delete_document(doc_id))
            self.documents_table.setCellWidget(row, 2, delete_btn)

    def _choose_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select PDF files",
            "",
            "PDF Files (*.pdf)",
        )
        if paths:
            self._upload_files(paths)

    def _upload_files(self, paths: list[str]) -> None:
        if not self.kb_id:
            return

        for path in paths:
            self._upload_single_file(path)

    def _upload_single_file(self, file_path: str) -> None:
        if not self.kb_id:
            return

        self._progress = QProgressDialog("Processing PDF...", "Cancel", 0, 100, self)
        self._progress.setWindowTitle("Uploading")
        self._progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._progress.setMinimumDuration(0)
        self._progress.setValue(0)

        self._upload_worker = UploadWorker(self.controller, self.kb_id, file_path)
        self._upload_worker.progress.connect(self._on_upload_progress)
        self._upload_worker.finished_ok.connect(self._on_upload_finished)
        self._upload_worker.failed.connect(self._on_upload_failed)
        self._progress.canceled.connect(self._upload_worker.terminate)
        self._upload_worker.start()

    def _on_upload_progress(self, value: int, message: str) -> None:
        if self._progress:
            self._progress.setValue(value)
            self._progress.setLabelText(message)

    def _on_upload_finished(self, _doc_id: str) -> None:
        if self._progress:
            self._progress.close()
        self.refresh_documents()

    def _on_upload_failed(self, message: str) -> None:
        if self._progress:
            self._progress.close()
        QMessageBox.critical(self, "Upload Failed", message)

    def _delete_document(self, doc_id: str) -> None:
        reply = QMessageBox.question(
            self,
            "Delete Document",
            "Delete this document and all its indexed chunks?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.controller.delete_document(doc_id)
            self.refresh_documents()

    @staticmethod
    def _format_date(value: str) -> str:
        if not value:
            return ""
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            return value[:16] if len(value) >= 16 else value

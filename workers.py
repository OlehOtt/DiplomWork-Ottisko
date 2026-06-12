"""Background workers for long-running operations."""

from __future__ import annotations

from PyQt6.QtCore import QThread, pyqtSignal

from controller import Controller


class UploadWorker(QThread):
    progress = pyqtSignal(int, str)
    finished_ok = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, controller: Controller, kb_id: str, file_path: str) -> None:
        super().__init__()
        self.controller = controller
        self.kb_id = kb_id
        self.file_path = file_path

    def run(self) -> None:
        try:
            doc_id = self.controller.upload_pdf(
                self.kb_id,
                self.file_path,
                progress_callback=lambda value, message: self.progress.emit(value, message),
            )
            self.finished_ok.emit(doc_id)
        except Exception as exc:
            self.failed.emit(str(exc))


class AskWorker(QThread):
    token = pyqtSignal(str)
    finished_ok = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self, controller: Controller, kb_id: str, question: str) -> None:
        super().__init__()
        self.controller = controller
        self.kb_id = kb_id
        self.question = question

    def run(self) -> None:
        try:
            for token in self.controller.ask_stream(self.question, self.kb_id):
                self.token.emit(token)
            self.finished_ok.emit()
        except Exception as exc:
            self.failed.emit(str(exc))

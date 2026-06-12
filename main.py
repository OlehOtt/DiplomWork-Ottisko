"""Entry point for the UX Research Knowledge Assistant desktop app."""

from __future__ import annotations

import logging
import sys

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication

from controller import Controller
from utils import ensure_data_dirs
from views.main_window import MainWindow

APP_STYLE = """
QMainWindow, QWidget {
    background-color: #eff6ff;   /* light blue background */
    color: #1e3a8a;              /* deep blue text */
    font-size: 14px;
}

/* Titles & text */
QLabel#screenTitle {
    font-size: 24px;
    font-weight: 700;
    color: #1e40af;
}

QLabel#screenSubtitle {
    color: #60a5fa;              /* soft blue instead of yellow */
}

QLabel#cardTitle {
    font-size: 18px;
    font-weight: 600;
    color: #1e3a8a;
}

QLabel#cardDescription {
    color: #3b82f6;
}

QLabel#cardMeta {
    color: #60a5fa;              /* light blue for metadata */
    font-size: 12px;
}

QLabel#emptyState {
    color: #6b7280;
    padding: 48px;
    font-size: 16px;
}

/* Cards - highly rounded with light blue border */
QFrame#kbCard {
    background: #ffffff;
    border: 1px solid #bfdbfe;
    border-radius: 24px;
    padding: 16px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
}

/* Drop zone - extra rounded, light blue dashed border */
QFrame#dropZone {
    background: #ffffff;
    border: 2px dashed #93c5fd;
    border-radius: 32px;
    padding: 24px;
}

QLabel#dropTitle {
    font-size: 18px;
    font-weight: 600;
    color: #2563eb;
}

QLabel#dropHint {
    color: #6b7280;
}

/* Buttons - pill shaped */
QPushButton {
    background-color: #dbeafe;
    border: none;
    border-radius: 24px;
    padding: 8px 18px;
    min-height: 32px;
    color: #1e3a8a;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #bfdbfe;
}

QPushButton#primaryButton {
    background-color: #3b82f6;
    color: white;
    font-weight: 600;
}

QPushButton#primaryButton:hover {
    background-color: #2563eb;
}

QPushButton#dangerButton {
    background-color: #fee2e2;
    color: #b91c1c;
}

QPushButton#dangerButton:hover {
    background-color: #fecaca;
}

/* Ask button - light blue variant (no yellow) */
QPushButton#askButton {
    background-color: #60a5fa;
    color: white;
    font-weight: 600;
}

QPushButton#askButton:hover {
    background-color: #3b82f6;
}

/* Inputs - rounded, light blue border */
QLineEdit, QTextEdit, QTableWidget {
    background: #ffffff;
    border: 1px solid #93c5fd;
    border-radius: 16px;
    padding: 8px 12px;
    selection-background-color: #bfdbfe;
}

QLineEdit:focus, QTextEdit:focus {
    border: 2px solid #3b82f6;
}

QTableWidget {
    border-radius: 16px;
    gridline-color: #dbeafe;
}

QHeaderView::section {
    background-color: #dbeafe;
    padding: 8px;
    border: none;
    font-weight: 600;
    color: #1e3a8a;
}

/* Scrollbars - subtle blue */
QScrollBar:vertical {
    background: #eff6ff;
    width: 12px;
    border-radius: 6px;
}

QScrollBar::handle:vertical {
    background: #93c5fd;
    border-radius: 6px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background: #60a5fa;        /* light blue on hover (instead of yellow) */
}

/* Progress bar - blue only */
QProgressBar {
    border: none;
    border-radius: 10px;
    background-color: #dbeafe;
    text-align: center;
    color: #1e3a8a;
}

QProgressBar::chunk {
    background-color: #3b82f6;
    border-radius: 10px;
}
"""


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def main() -> int:
    configure_logging()
    ensure_data_dirs()

    app = QApplication(sys.argv)
    app.setApplicationName("UX Research Knowledge Assistant")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(APP_STYLE)

    controller = Controller()
    window = MainWindow(controller)
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
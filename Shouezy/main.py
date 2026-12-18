"""Shouezy ERP - entry point."""
import logging
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from shouezy.config import LOG_PATH
from shouezy.database import init_db
from shouezy.services import auto_backup
from shouezy.ui.app import Controller
from shouezy.ui.styles import STYLE


def main():
    logging.basicConfig(filename=str(LOG_PATH), level=logging.ERROR)
    init_db()
    app = QApplication(sys.argv)
    app.setApplicationName("Shouezy")
    app.setLayoutDirection(Qt.RightToLeft)
    fams = set(QFontDatabase.families())
    chosen = next((f for f in ("Cairo", "Tajawal", "IBM Plex Sans Arabic", "Segoe UI", "Tahoma", "Arial") if f in fams), "Segoe UI")
    app.setFont(QFont(chosen, 10))
    app.setStyleSheet(STYLE)
    app.aboutToQuit.connect(auto_backup)
    controller = Controller()
    controller.start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

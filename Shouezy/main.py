"""Shouezy ERP - entry point."""
import ctypes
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
from shouezy.ui.widgets import apply_app_icon


def main():
    logging.basicConfig(filename=str(LOG_PATH), level=logging.ERROR)
    init_db()
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Shouezy.ERP.Desktop")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("Shouezy")
    apply_app_icon(app)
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

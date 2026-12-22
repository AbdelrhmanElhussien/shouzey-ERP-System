"""Application controller: login / session / main window lifecycle."""
from PySide6.QtWidgets import QDialog

from .. import services
from .dialogs import ChangePasswordDialog, GoogleDriveSetupDialog
from .login import LoginWindow
from .main_window import MainWindow
from .splash import SplashWindow
from .widgets import apply_app_icon


class Controller:
    def __init__(self):
        self.splash = None
        self.login = None
        self.win = None
        self._gdrive_prompted = False

    def start(self):
        services.clear_session()
        self.splash = SplashWindow(5_000)
        self.splash.finished.connect(self.show_login)
        apply_app_icon()
        self.splash.show()

    def show_login(self):
        self.login = LoginWindow()
        self.login.logged_in.connect(self.enter)
        apply_app_icon()
        self.login.show()

    def enter(self, user):
        services.set_setting("session_user", str(user.id))
        if user.must_change:
            dlg = ChangePasswordDialog(user.id, forced=True)
            if dlg.exec() != QDialog.Accepted:
                services.clear_session()
                if not self.login:
                    self.show_login()
                return
            user = services.get_user(user.id)
        if not self._gdrive_prompted and services.needs_gdrive_setup():
            self._gdrive_prompted = True
            GoogleDriveSetupDialog().exec()
        self.win = MainWindow(user)
        self.win.logout_requested.connect(self.logout)
        apply_app_icon()
        self.win.show()
        if self.login:
            self.login.close()
            self.login = None

    def logout(self):
        old = self.win
        services.logout(old.user.id)
        self.show_login()
        old.close()
        self.win = None

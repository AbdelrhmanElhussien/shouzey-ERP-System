"""Application controller: login / session / main window lifecycle."""
from PySide6.QtWidgets import QDialog

from .. import services
from .dialogs import ChangePasswordDialog
from .login import LoginWindow
from .main_window import MainWindow


class Controller:
    def __init__(self):
        self.login = None
        self.win = None

    def start(self):
        services.clear_session()
        self.show_login()

    def show_login(self):
        self.login = LoginWindow()
        self.login.logged_in.connect(self.enter)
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
        self.win = MainWindow(user)
        self.win.logout_requested.connect(self.logout)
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

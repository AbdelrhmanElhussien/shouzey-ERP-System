"""Login window."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QLineEdit, QVBoxLayout, QWidget, QHBoxLayout

from .. import services
from ..services import ServiceError
from .widgets import Card, btn


class LoginWindow(QWidget):
    logged_in = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shouezy - تسجيل الدخول")
        self.setObjectName("page")
        self.resize(900, 640)
        outer = QHBoxLayout(self)
        card = Card()
        card.setFixedWidth(400)
        v = QVBoxLayout(card)
        v.setContentsMargins(36, 36, 36, 36)
        v.setSpacing(14)
        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        path = services.get_logo_path()
        if path:
            logo.setPixmap(QPixmap(path).scaled(240, 110, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            logo.setText("Shouezy 👠")
            logo.setStyleSheet("font-size:34px;font-weight:bold;color:#FF2E63;")
        v.addWidget(logo)
        sub = QLabel("تسجيل الدخول إلى النظام")
        sub.setAlignment(Qt.AlignCenter)
        sub.setObjectName("muted")
        v.addWidget(sub)
        self.user = QLineEdit()
        self.user.setPlaceholderText("اسم المستخدم")
        self.pw = QLineEdit()
        self.pw.setPlaceholderText("كلمة المرور")
        self.pw.setEchoMode(QLineEdit.Password)
        self.err = QLabel("")
        self.err.setStyleSheet("color:#D6254F;")
        self.err.setAlignment(Qt.AlignCenter)
        go = btn("دخول")
        go.setMinimumHeight(44)
        go.clicked.connect(lambda *_: self.submit())
        self.user.returnPressed.connect(self.pw.setFocus)
        self.pw.returnPressed.connect(self.submit)
        for w in (self.user, self.pw, self.err, go):
            v.addWidget(w)
        outer.addStretch()
        outer.addWidget(card, 0, Qt.AlignVCenter)
        outer.addStretch()

    def submit(self):
        try:
            u = services.authenticate(self.user.text(), self.pw.text())
        except ServiceError as e:
            self.err.setText(str(e))
            return
        self.pw.clear()
        self.logged_in.emit(u)

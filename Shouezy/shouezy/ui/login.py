"""Modern Light Neon Login window."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from .. import services
from ..services import ServiceError
from . import theme as T
from .icons import get_icon, icon_pixmap
from .widgets import Card, btn


class LoginWindow(QWidget):
    logged_in = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shouezy ERP - تسجيل الدخول")
        self.setObjectName("page")
        self.resize(960, 660)
        self.setStyleSheet(
            f"QWidget#page{{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,"
            f"stop:0 {T.BG_MAIN},stop:0.5 {T.BG_SECONDARY},stop:1 {T.BG_MAIN});}}"
        )

        outer = QHBoxLayout(self)
        card = Card()
        card.setFixedWidth(420)
        v = QVBoxLayout(card)
        v.setContentsMargins(40, 40, 40, 36)
        v.setSpacing(14)

        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("border:none;background:transparent;")
        path = services.get_logo_path()
        if path:
            logo.setPixmap(QPixmap(path).scaled(220, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            badge = QLabel()
            badge.setFixedSize(64, 64)
            badge.setAlignment(Qt.AlignCenter)
            badge.setStyleSheet(f"background:{T.GRAD_PRIMARY};border-radius:18px;border:none;")
            badge.setPixmap(icon_pixmap("shopping-cart", T.WHITE, 30))
            v.addWidget(badge, 0, Qt.AlignCenter)
            logo.setText("Shouezy ERP")
            logo.setStyleSheet(f"font-size:30px;font-weight:bold;color:{T.TEXT_PRIMARY};border:none;background:transparent;")
        v.addWidget(logo)

        sub = QLabel("تسجيل الدخول إلى النظام")
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet(f"color:{T.TEXT_SECONDARY};font-size:14px;border:none;background:transparent;margin-bottom:6px;")
        v.addWidget(sub)

        u_lbl = QLabel("اسم المستخدم")
        u_lbl.setStyleSheet(f"font-size:13px;font-weight:600;color:{T.TEXT_PRIMARY};border:none;background:transparent;")
        self.user = QLineEdit()
        self.user.setPlaceholderText("أدخل اسم المستخدم")
        self.user.setMinimumHeight(40)
        self.user.addAction(get_icon("user-round", T.TEXT_MUTED, 16), QLineEdit.LeadingPosition)

        p_lbl = QLabel("كلمة المرور")
        p_lbl.setStyleSheet(f"font-size:13px;font-weight:600;color:{T.TEXT_PRIMARY};border:none;background:transparent;")
        self.pw = QLineEdit()
        self.pw.setPlaceholderText("أدخل كلمة المرور")
        self.pw.setMinimumHeight(40)
        self.pw.setEchoMode(QLineEdit.Password)
        self.pw.addAction(get_icon("lock", T.TEXT_MUTED, 16), QLineEdit.LeadingPosition)

        self.err = QLabel("")
        self.err.setWordWrap(True)
        self.err.setStyleSheet(f"color:{T.DANGER_DARK};font-size:13px;font-weight:600;border:none;background:transparent;")
        self.err.setAlignment(Qt.AlignCenter)

        go = btn("تسجيل الدخول", "primary", icon_name="log-out", icon_size=18)
        go.setMinimumHeight(44)
        go.clicked.connect(lambda *_: self.submit())

        self.user.returnPressed.connect(self.pw.setFocus)
        self.pw.returnPressed.connect(self.submit)

        v.addWidget(u_lbl)
        v.addWidget(self.user)
        v.addWidget(p_lbl)
        v.addWidget(self.pw)
        v.addWidget(self.err)
        v.addWidget(go)

        foot = QLabel("Shouezy ERP — Modern Light Neon Edition")
        foot.setAlignment(Qt.AlignCenter)
        foot.setStyleSheet(f"color:{T.TEXT_MUTED};font-size:11px;margin-top:8px;border:none;background:transparent;")
        v.addWidget(foot)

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

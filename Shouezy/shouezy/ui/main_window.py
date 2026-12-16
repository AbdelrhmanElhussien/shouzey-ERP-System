"""Main window with the right-hand scrolling sidebar."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFileDialog, QHBoxLayout, QLabel, QMainWindow,
                               QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from .. import services
from ..config import ROLE_ADMIN, ROLE_LABELS
from .dialogs import UserDialog
from .pages_a import Dashboard, InventoryPage, POSPage
from .pages_b import (ActivityPage, EmployeesPage, ExpensesPage, ReportsPage, SalesPage, SettingsPage)
from .pages_debts import MerchantDebtsPage
from .widgets import ask, safe


class MainWindow(QMainWindow):
    logout_requested = Signal()

    def __init__(self, user):
        super().__init__()
        self.user = user
        self.setWindowTitle("Shouezy ERP")
        self.resize(1360, 820)
        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        self.stack = QStackedWidget()
        h.addWidget(self.build_sidebar())  # first widget = right side in RTL
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.pages = []
        admin = user.role == ROLE_ADMIN
        dash = Dashboard(user)
        dash.data_reset.connect(self.on_data_reset)
        defs = [("📊  لوحة التحكم", dash, False), ("🛒  نقطة البيع", POSPage(user), False),
                ("👟  المخزون", InventoryPage(user), False), ("🧾  الفواتير والمرتجعات", SalesPage(user), False),
                ("💸  المصروفات", ExpensesPage(user), True), ("📒  ديون التجار", MerchantDebtsPage(user), True),
                ("📈  التقارير والأرباح", ReportsPage(user), True), ("👥  الموظفون", EmployeesPage(user), True),
                ("📝  سجل النشاط", ActivityPage(user), True),
                ("⚙️  الإعدادات", SettingsPage(user, self.update_logo, QApplication.quit), True)]
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        for title, page, admin_only in defs:
            if admin_only and not admin:
                continue
            idx = self.stack.addWidget(page)
            b = QPushButton(title)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda *_, i=idx: self.go(i))
            self.group.addButton(b)
            self.nav_layout.addWidget(b)
            self.pages.append(b)
        self.nav_layout.addStretch()
        self.pages[0].setChecked(True)
        self.go(0)

    def build_sidebar(self):
        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(260)
        v = QVBoxLayout(side)
        v.setContentsMargins(14, 18, 14, 14)
        v.setSpacing(10)
        self.logo = QPushButton()
        self.logo.setObjectName("logo")
        self.logo.setCursor(Qt.PointingHandCursor)
        self.logo.setToolTip("اضغط لتغيير الشعار")
        self.logo.setMinimumHeight(90)
        self.logo.clicked.connect(lambda *_: self.pick_logo())
        v.addWidget(self.logo)
        self.who = QLabel()
        self.who.setAlignment(Qt.AlignCenter)
        self.who.setStyleSheet("color:#9A9CAE;")
        v.addWidget(self.who)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        box = QWidget()
        box.setObjectName("navbox")
        self.nav_layout = QVBoxLayout(box)
        self.nav_layout.setContentsMargins(0, 0, 0, 0)
        self.nav_layout.setSpacing(4)
        scroll.setWidget(box)
        v.addWidget(scroll, 1)
        for text, fn in (("👤  تعديل حسابي", self.edit_me), ("🚪  تسجيل الخروج", self.logout),
                         ("⛔  إغلاق البرنامج", self.quit_app)):
            b = QPushButton(text)
            b.setObjectName("sidebtn")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda *_, f=fn: f())
            v.addWidget(b)
        self.update_logo()
        self.update_who()
        return side

    def update_who(self):
        self.who.setText(f"{self.user.name} — {ROLE_LABELS[self.user.role]}")

    def update_logo(self):
        path = services.get_logo_path()
        if path:
            self.logo.setText("")
            pm = QPixmap(path).scaled(200, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.logo.setIcon(pm)
            self.logo.setIconSize(pm.size())
        else:
            self.logo.setIcon(QPixmap())
            self.logo.setText("Shouezy 👠")

    @safe
    def pick_logo(self):
        p, _ = QFileDialog.getOpenFileName(self, "اختر شعار المحل", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if p:
            services.set_logo(p)
            self.update_logo()

    def on_data_reset(self):
        for i in range(self.stack.count()):
            w = self.stack.widget(i)
            if hasattr(w, "clear"):
                w.clear()
            if hasattr(w, "iid"):
                w.iid = None
            if hasattr(w, "refresh"):
                w.refresh()

    def go(self, idx):
        self.stack.setCurrentIndex(idx)
        page = self.stack.widget(idx)
        if hasattr(page, "refresh"):
            page.refresh()

    def edit_me(self):
        d = UserDialog(self.user, self.user, True, self)
        if d.exec():
            self.user = services.get_user(self.user.id)
            self.update_who()

    def logout(self):
        if ask(self, "هل تريد تسجيل الخروج؟"):
            self.logout_requested.emit()

    def quit_app(self):
        if ask(self, "هل تريد إغلاق البرنامج؟"):
            QApplication.quit()

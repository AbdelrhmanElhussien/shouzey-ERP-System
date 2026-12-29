"""Main window with Modern Light Neon right-hand sidebar."""
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow,
                               QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from .. import services
from ..config import ROLE_ADMIN, ROLE_LABELS
from . import theme as T
from .dialogs import UserDialog
from .icons import get_icon, icon_pixmap
from .pages_a import Dashboard, InventoryPage, POSPage
from .pages_b import ActivityPage, EmployeesPage, ExpensesPage, ReportsPage, SalesPage, SettingsPage
from .pages_debts import MerchantDebtsPage
from .widgets import apply_app_icon, ask, circular_logo_pixmap, safe


class MainWindow(QMainWindow):
    logout_requested = Signal()

    def __init__(self, user):
        super().__init__()
        self.user = user
        self.setWindowTitle("Shouezy ERP")
        self.resize(1380, 840)
        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        self.stack = QStackedWidget()
        h.addWidget(self.build_sidebar())  # first widget = right side in RTL
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.pages = []  # list of (button, icon_name)
        self._inner_pages = []
        admin = user.role == ROLE_ADMIN
        dash = Dashboard(user)
        dash.data_reset.connect(self.on_data_reset)
        inv_page = InventoryPage(user)
        defs = [
            ("layout-dashboard", "لوحة التحكم", dash, False),
            ("shopping-cart", "نقطة البيع", POSPage(user), False),
            ("package", "المخزون", inv_page, False),
            ("receipt-text", "الفواتير والمرتجعات", SalesPage(user), False),
            ("wallet", "المصروفات", ExpensesPage(user), True),
            ("hand-coins", "ديون التجار", MerchantDebtsPage(user), True),
            ("chart-pie", "التقارير والأرباح", ReportsPage(user), True),
            ("users", "الموظفون", EmployeesPage(user), True),
            ("activity", "سجل النشاط", ActivityPage(user), True),
            ("settings", "الإعدادات", SettingsPage(user, self.update_logo, QApplication.quit), True),
        ]
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        for icon_name, title, page, admin_only in defs:
            if admin_only and not admin:
                continue
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setStyleSheet(f"QScrollArea{{background:{T.BG_MAIN};border:none;}}")
            scroll.setWidget(page)
            idx = self.stack.addWidget(scroll)
            self._inner_pages.append(page)
            b = QPushButton(f"  {title}")
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIconSize(QSize(T.ICON_MD, T.ICON_MD))
            b.clicked.connect(lambda *_, i=idx: self.go(i))
            self.group.addButton(b)
            self.nav_layout.addWidget(b)
            self.pages.append((b, icon_name))
        self.nav_layout.addStretch()
        self.pages[0][0].setChecked(True)
        self.go(0)
        # Preload inventory once in the background when entering the app
        inv_page.preload()

    def build_sidebar(self):
        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(T.SIDEBAR_WIDTH)
        v = QVBoxLayout(side)
        v.setContentsMargins(16, 20, 16, 16)
        v.setSpacing(12)

        self.logo = QPushButton()
        self.logo.setObjectName("logo")
        self.logo.setCursor(Qt.PointingHandCursor)
        self.logo.setToolTip("اضغط لتغيير شعار المحل")
        self.logo.setMinimumHeight(76)
        self.logo.clicked.connect(lambda *_: self.pick_logo())
        v.addWidget(self.logo)

        # User profile card
        profile = QFrame()
        profile.setObjectName("sidebarProfile")
        pl = QHBoxLayout(profile)
        pl.setContentsMargins(12, 10, 12, 10)
        pl.setSpacing(10)
        avatar = QLabel()
        avatar.setFixedSize(36, 36)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setStyleSheet(f"background:{T.GRAD_PRIMARY};border-radius:18px;border:none;")
        avatar.setPixmap(icon_pixmap("user-round", T.WHITE, 18))
        info_col = QVBoxLayout()
        info_col.setSpacing(1)
        self.who_name = QLabel()
        self.who_name.setStyleSheet(f"font-weight:bold;font-size:13px;color:{T.WHITE};border:none;background:transparent;")
        self.who_role = QLabel()
        self.who_role.setStyleSheet(f"font-size:11px;color:{T.TEXT_MUTED};border:none;background:transparent;")
        info_col.addWidget(self.who_name)
        info_col.addWidget(self.who_role)
        pl.addWidget(avatar)
        pl.addLayout(info_col, 1)
        v.addWidget(profile)

        # Scrollable nav list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        box = QWidget()
        box.setObjectName("navbox")
        self.nav_layout = QVBoxLayout(box)
        self.nav_layout.setContentsMargins(0, 4, 0, 4)
        self.nav_layout.setSpacing(4)
        scroll.setWidget(box)
        v.addWidget(scroll, 1)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background:#243C5C;max-height:1px;border:none;")
        v.addWidget(sep)

        for text, icon_name, fn, obj_name, col in (
            ("تعديل حسابي", "user-round", self.edit_me, "sidebtn", "#93C5FD"),
            ("تسجيل الخروج", "log-out", self.logout, "sidebtn", "#CBD5E1"),
            ("إغلاق البرنامج", "power", self.quit_app, "sidebtnDanger", "#FDA4AF"),
        ):
            b = QPushButton(f"  {text}")
            b.setObjectName(obj_name)
            b.setIcon(get_icon(icon_name, col, 17))
            b.setIconSize(QSize(17, 17))
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda *_, f=fn: f())
            v.addWidget(b)

        copy_lbl = QLabel("MADE BY\n👨🏾‍💻ABDELRHMAN ELHUSSIEN 2027")
        copy_lbl.setAlignment(Qt.AlignCenter)
        copy_lbl.setStyleSheet(f"color:{T.TEXT_MUTED};font-size:11px;margin-top:4px;border:none;background:transparent;")
        v.addWidget(copy_lbl)

        self.update_logo()
        self.update_who()
        return side

    def _sync_nav_icons(self):
        for b, icon_name in self.pages:
            color = T.WHITE if b.isChecked() else "#93C5FD"
            b.setIcon(get_icon(icon_name, color, T.ICON_MD))

    def update_who(self):
        self.who_name.setText(self.user.name)
        self.who_role.setText(ROLE_LABELS[self.user.role])

    def update_logo(self):
        path = services.get_logo_path()
        apply_app_icon()
        if path:
            self.logo.setText("")
            pm = circular_logo_pixmap(path, 76)
            self.logo.setIcon(pm)
            self.logo.setIconSize(pm.size())
        else:
            pm = circular_logo_pixmap(None, 42)
            self.logo.setIcon(pm)
            self.logo.setIconSize(pm.size())
            self.logo.setText("  Shouezy ERP")

    @safe
    def pick_logo(self):
        p, _ = QFileDialog.getOpenFileName(self, "اختر شعار المحل", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if p:
            services.set_logo(p)
            self.update_logo()

    def on_data_reset(self):
        for w in self._inner_pages:
            if hasattr(w, "clear"):
                w.clear()
            if hasattr(w, "iid"):
                w.iid = None
            if hasattr(w, "refresh"):
                if isinstance(w, InventoryPage):
                    w.refresh(force=True)
                else:
                    w.refresh()

    def go(self, idx):
        self.stack.setCurrentIndex(idx)
        self._sync_nav_icons()
        page = self._inner_pages[idx]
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

"""Dashboard, Inventory and POS pages — Modern Light Neon."""
from datetime import date, datetime

from PySide6.QtCore import QElapsedTimer, QLocale, QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QCalendarWidget, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFrame,
                               QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListView, QListWidget,
                               QListWidgetItem, QScrollArea, QSpinBox, QStackedWidget, QVBoxLayout, QWidget)

from .. import services
from ..config import COLOR_HEX, COLORS, LOW_STOCK, LOYALTY_DISCOUNT_PCT, PAYMENTS, ROLE_ADMIN, SIZES
from . import theme as T
from .dialogs import DailyDeductionDialog, FollowUpDialog, InvoiceDialog, ProductDialog, StockDialog
from .icons import get_icon, icon_pixmap
from .widgets import (Card, EmptyState, LoaderWidget, NotificationCard, StatCard, ask, bind, btn, fill, icon_btn,
                      info, make_table, money, muted, pixmap_for, safe, search_input, section_label, title_label)


def page_layout(page, title, subtitle=None):
    page.setObjectName("page")
    lay = QVBoxLayout(page)
    lay.setContentsMargins(24, 22, 24, 22)
    lay.setSpacing(16)
    head = QVBoxLayout()
    head.setSpacing(2)
    head.addWidget(title_label(title))
    if subtitle:
        sub = QLabel(subtitle)
        sub.setObjectName("muted")
        head.addWidget(sub)
    lay.addLayout(head)
    return lay


# ===================================================================== Dashboard
class Dashboard(QWidget):
    data_reset = Signal()

    def __init__(self, user):
        super().__init__()
        self.user = user
        self.admin = user.role == ROLE_ADMIN
        self.setObjectName("page")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(16)

        # Header row with title + modern light clock/calendar card + admin actions
        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        tcol = QVBoxLayout()
        tcol.setSpacing(2)
        tcol.addWidget(title_label("لوحة التحكم"))
        sub = QLabel(f"مرحباً {user.name} — Shouezy ERP")
        sub.setObjectName("muted")
        tcol.addWidget(sub)
        hdr.addLayout(tcol)
        hdr.addStretch()

        clock_card = Card()
        clay = QHBoxLayout(clock_card)
        clay.setContentsMargins(14, 8, 14, 8)
        clay.setSpacing(12)
        clock_ic = QLabel()
        clock_ic.setPixmap(icon_pixmap("clock", T.PRIMARY_BLUE, 18))
        self.clock_lbl = QLabel()
        self.clock_lbl.setStyleSheet(
            f"color:{T.PRIMARY_BLUE};font-size:15px;font-weight:bold;border:none;background:transparent;"
        )
        self.date_lbl = QLabel()
        self.date_lbl.setStyleSheet(
            f"color:{T.TEXT_SECONDARY};font-size:13px;border:none;background:transparent;"
        )
        cal_btn = btn("النتيجة", "flat2", icon_name="calendar-days", icon_size=15)
        cal_btn.setStyleSheet(
            f"background:{T.BG_SECONDARY};color:{T.PRIMARY_BLUE};border:1px solid {T.BORDER};"
            f"border-radius:10px;padding:5px 12px;font-weight:600;"
        )
        bind(cal_btn, self.open_calendar)
        clay.addWidget(clock_ic)
        clay.addWidget(self.clock_lbl)
        clay.addWidget(self.date_lbl)
        clay.addWidget(cal_btn)
        hdr.addWidget(clock_card)
        root.addLayout(hdr)

        if self.admin:
            abar = QHBoxLayout()
            ded_btn = btn("تسجيل الخصم اليومي من الربح", "flat2", icon_name="wallet")
            bind(ded_btn, self.open_daily_deduction)
            abar.addWidget(ded_btn)
            abar.addStretch()
            reset_btn = btn("مسح كل البيانات للتجربة", "danger", icon_name="trash-2")
            bind(reset_btn, self.reset_data)
            abar.addWidget(reset_btn)
            root.addLayout(abar)

        # Notification banners
        self.ded_banner = NotificationCard(
            "الساعة 10 مساءً أو بعدها: يرجى إدخال الخصم اليومي من الربح (إيجار / كهرباء / جمعية ...)",
            tone="warning", icon_name="bell", action_text="إدخال الخصم الآن", on_action=self.open_daily_deduction,
        )
        self.ded_banner.setVisible(False)
        root.addWidget(self.ded_banner)

        self.fu_banner = NotificationCard(
            "", tone="info", icon_name="message-circle",
            action_text="إرسال رسائل المتابعة", on_action=self.open_followups,
        )
        self.fu_banner.setVisible(False)
        root.addWidget(self.fu_banner)

        self.rent_banner = NotificationCard("", tone="warning", icon_name="calendar-days")
        self.rent_banner.setVisible(False)
        root.addWidget(self.rent_banner)

        # KPI Grid
        self.cards = {}
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(14)
        specs = [
            ("today", "مبيعات اليوم", T.ACCENT_SALES, "trending-up"),
            ("month", "مبيعات الشهر", T.PRIMARY_BLUE_DARK, "chart-line"),
            ("shipping", "الشحن (الشهر)", T.ACCENT_SHIPPING, "truck"),
            ("items", "القطع المباعة (الشهر)", T.ACCENT_CREDIT, "package"),
        ]
        if self.admin:
            specs += [
                ("cogs", "تكلفة البضاعة (الشهر)", T.ACCENT_COST, "wallet"),
                ("profit", "صافي الربح (الشهر)", T.ACCENT_PROFIT, "chart-line"),
                ("returns", "المرتجعات (الشهر)", T.ACCENT_RETURNS, "rotate-ccw"),
                ("receivables", "ليك عند العملاء", T.INFO, "users"),
                ("payables", "عليك للتجار", T.ACCENT_DEBTS, "hand-coins"),
            ]
        cols = 4 if len(specs) > 4 else len(specs)
        for i, (key, title, color, ic) in enumerate(specs):
            c = StatCard(title, color, ic)
            self.cards[key] = c
            kpi_grid.addWidget(c, i // cols, i % cols)
        root.addLayout(kpi_grid)

        # Bottom tables
        bottom = QHBoxLayout()
        bottom.setSpacing(16)

        c1 = Card()
        l1 = QVBoxLayout(c1)
        l1.setContentsMargins(18, 16, 18, 16)
        l1.setSpacing(10)
        l1.addWidget(section_label("تنبيهات المخزون (كمية 5 أو أقل)", "triangle-alert", T.WARNING))
        self.low = make_table(["الموديل", "اللون", "المقاس", "الكمية"])
        self.low_empty = EmptyState("المخزون ممتاز — لا توجد نواقص حالياً", "circle-check")
        l1.addWidget(self.low, 1)
        l1.addWidget(self.low_empty)
        bottom.addWidget(c1, 3)

        if self.admin:
            c2 = Card()
            l2 = QVBoxLayout(c2)
            l2.setContentsMargins(18, 16, 18, 16)
            l2.setSpacing(10)
            l2.addWidget(section_label("المبيعات حسب الموظف (الشهر)", "users", T.PRIMARY_BLUE))
            self.emp = make_table(["الموظف", "عدد الفواتير", "المبيعات"])
            self.emp_empty = EmptyState("لا توجد مبيعات مسجلة هذا الشهر", "inbox")
            l2.addWidget(self.emp, 1)
            l2.addWidget(self.emp_empty)
            bottom.addWidget(c2, 2)
        root.addLayout(bottom, 1)

        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self.update_clock)
        self._clock_timer.start(1000)
        self.update_clock()

        self._alert_timer = QTimer(self)
        self._alert_timer.timeout.connect(self.check_daily_alert)
        self._alert_timer.start(60_000)

    @safe
    def refresh(self):
        today = date.today()
        rt = services.period_report(today, today)
        rm = services.period_report(today.replace(day=1), today)
        self.cards["today"].set(money(rt["net_sales"]))
        self.cards["month"].set(money(rm["net_sales"]))
        self.cards["shipping"].set(money(rm["shipping"]))
        self.cards["items"].set(str(rm["items_sold"]))
        if self.admin:
            self.cards["cogs"].set(money(rm["cogs"]))
            self.cards["profit"].set(money(rm["net_profit"]), danger=rm["net_profit"] < 0)
            self.cards["returns"].set(money(rm["returns"]))
            debts = services.debts_summary()
            self.cards["payables"].set(money(debts["payables"]))
            self.cards["receivables"].set(money(debts["receivables"]))
            emp_rows = [(n, v[0], money(v[1])) for n, v in rm["by_emp"]]
            fill(self.emp, emp_rows)
            self.emp.setVisible(bool(emp_rows))
            self.emp_empty.setVisible(not emp_rows)

        low_rows = [(x["name"], x["color"], x["size"], x["qty"]) for x in services.low_stock()]
        fill(self.low, low_rows)
        self.low.setVisible(bool(low_rows))
        self.low_empty.setVisible(not low_rows)

        rem = services.rent_reminder(today) if self.admin else None
        if rem:
            d = rem["days_left"]
            amt = f" ({money(rem['amount'])})" if rem["amount"] > 0 else ""
            if d == 0:
                self.rent_banner.set_state(f"النهاردة معاد الدفع — الإيجار الشهري{amt}", "danger", "bell")
            else:
                tone = "warning" if d <= 3 else "neutral"
                self.rent_banner.set_state(
                    f"تذكير الإيجار: باقي {d} يوم على معاد الدفع ({rem['due'].strftime('%Y-%m-%d')}){amt}",
                    tone, "calendar-days",
                )
            self.rent_banner.setVisible(True)
        else:
            self.rent_banner.setVisible(False)
        self.check_daily_alert()

    def check_daily_alert(self):
        self.ded_banner.setVisible(self.admin and services.needs_daily_deduction_alert())
        services.process_auto_followups(self.user.id, 12)
        due = services.due_followups(12)
        if due:
            self.fu_banner.set_state(
                f"يوجد {len(due)} عميل مرّ 12 ساعة على استلامهم الفاتورة — جاهزون لرسالة متابعة الرضا والطلبات",
                "info", "message-circle",
            )
            self.fu_banner.setVisible(True)
        else:
            self.fu_banner.setVisible(False)

    def update_clock(self):
        now = datetime.now()
        days = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
        months = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
                  "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
        h = now.hour % 12 or 12
        ampm = "ص" if now.hour < 12 else "م"
        self.clock_lbl.setText(f"{h:02d}:{now.minute:02d}:{now.second:02d} {ampm}")
        self.date_lbl.setText(f"{days[now.weekday()]}، {now.day} {months[now.month - 1]} {now.year}")

    def open_calendar(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("النتيجة")
        dlg.setMinimumSize(420, 350)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(16, 16, 16, 16)
        cal = QCalendarWidget()
        cal.setLocale(QLocale(QLocale.Arabic, QLocale.Egypt))
        cal.setGridVisible(True)
        cal.setStyleSheet(
            f"QCalendarWidget QWidget#qt_calendar_navigationbar{{background:{T.GRAD_PRIMARY};color:white;border-radius:10px;}}"
            "QCalendarWidget QToolButton{color:white;font-weight:bold;background:transparent;padding:6px;}"
            f"QCalendarWidget QAbstractItemView:enabled{{selection-background-color:{T.PRIMARY_BLUE};selection-color:white;}}"
        )
        lay.addWidget(cal)
        close_btn = btn("إغلاق", "flat2")
        close_btn.clicked.connect(dlg.accept)
        lay.addWidget(close_btn, 0, Qt.AlignLeft)
        dlg.exec()

    def open_followups(self):
        FollowUpDialog(self.user, self).exec()
        self.check_daily_alert()

    def open_daily_deduction(self):
        if DailyDeductionDialog(self.user, self).exec():
            self.refresh()

    @safe
    def reset_data(self):
        if ask(self, "هل أنت متأكد من مسح كل البيانات (الموديلات، الصور، الفواتير، المرتجعات، المصروفات، ديون التجار، وسجل النشاط)؟\nسيتم حفظ نسخة احتياطية تلقائياً قبل المسح، وستبقى حسابات المستخدمين كما هي."):
            services.reset_all_data(self.user.id)
            self.data_reset.emit()
            info(self, "تم مسح جميع بيانات التجربة من قاعدة البيانات والواجهة بنجاح")
            self.refresh()


# ===================================================================== Inventory
class SizeChip(QFrame):
    def __init__(self, v, uid, on_delete, on_empty=None):
        super().__init__()
        self.vid, self.uid, self.on_empty = v.id, uid, on_empty
        self.setObjectName("chip")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 5, 10, 5)
        lay.setSpacing(6)
        lbl = QLabel(f"مقاس {v.size}")
        lbl.setMinimumWidth(58)
        lbl.setStyleSheet(f"font-weight:600;color:{T.TEXT_PRIMARY};border:none;background:transparent;")
        self.spin = QSpinBox()
        self.spin.setRange(0, 99999)
        self.spin.setButtonSymbols(QSpinBox.NoButtons)
        self.spin.setAlignment(Qt.AlignCenter)
        self.spin.setFixedWidth(58)
        self.spin.setKeyboardTracking(False)
        self.spin.setValue(v.qty)
        minus = icon_btn("minus", "تقليل", "mini", 28)
        plus = icon_btn("plus", "زيادة", "mini", 28)
        rm = icon_btn("trash-2", "حذف المقاس", "danger", 28, T.DANGER_DARK)
        minus.clicked.connect(lambda *_: self.spin.setValue(max(0, self.spin.value() - 1)))
        plus.clicked.connect(lambda *_: self.spin.setValue(self.spin.value() + 1))
        rm.clicked.connect(lambda *_: on_delete(self.vid, v.size))
        for w in (lbl, minus, self.spin, plus, rm):
            lay.addWidget(w)
        self.spin.valueChanged.connect(self.changed)
        self.paint(v.qty)

    def paint(self, q):
        bg, bd = (T.DANGER_LIGHT, "#FECDD3") if q <= LOW_STOCK else (T.BG_MAIN, T.BORDER)
        self.setStyleSheet(f"QFrame#chip{{background:{bg};border:1px solid {bd};border-radius:10px;}}")

    @safe
    def changed(self, val):
        if services.set_qty(self.uid, self.vid, val):
            if self.on_empty:
                QTimer.singleShot(0, self.on_empty)
            return
        self.paint(val)


class ProductCard(Card):
    def __init__(self, product, user, refresh_cb):
        super().__init__()
        self.p, self.user, self.refresh_cb = product, user, refresh_cb
        admin = user.role == ROLE_ADMIN
        root = QHBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(18)

        left = QVBoxLayout()
        left.setSpacing(8)
        img = QLabel()
        img.setPixmap(pixmap_for(product.image, 128))
        img.setFixedSize(128, 128)
        img.setAlignment(Qt.AlignCenter)
        img.setStyleSheet(f"background:{T.BG_MAIN};border:1px solid {T.BORDER};border-radius:14px;")
        chg = btn("تغيير الصورة", "flat2", icon_name="image", icon_size=14)
        bind(chg, self.change_image)
        left.addWidget(img)
        left.addWidget(chg)
        left.addStretch()
        root.addLayout(left)

        right = QVBoxLayout()
        right.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(10)
        name = QLabel(product.name)
        name.setStyleSheet(f"font-size:18px;font-weight:bold;color:{T.TEXT_PRIMARY};border:none;background:transparent;")
        price = f"البيع: {money(product.selling_price)}"
        if admin:
            price += f"  |  الشراء: {money(product.purchase_price)}"
        total = sum(v.qty for v in product.variants)
        head.addWidget(name)
        head.addWidget(muted(price))
        tot_badge = QLabel(f"إجمالي: {total}")
        tot_badge.setStyleSheet(
            f"background:{T.BG_SECONDARY};color:{T.PRIMARY_BLUE};border-radius:10px;"
            "padding:3px 10px;font-size:12px;font-weight:bold;border:none;"
        )
        head.addWidget(tot_badge)
        head.addStretch()
        e = btn("تعديل", "flat2", icon_name="pencil", icon_size=14)
        a = btn("ألوان / مقاسات", "flat2", icon_name="plus", icon_size=14)
        bind(e, self.edit)
        bind(a, self.add_stock)
        head.addWidget(e)
        head.addWidget(a)
        if admin:
            d = btn("حذف الموديل", "danger", icon_name="trash-2", icon_size=14)
            bind(d, self.delete)
            head.addWidget(d)
        right.addLayout(head)

        by_color = {}
        for v in product.variants:
            by_color.setdefault(v.color, []).append(v)
        if not by_color:
            right.addWidget(muted("لا توجد كميات — استخدم «ألوان / مقاسات» لإضافتها"))
        for color in COLORS:
            if color not in by_color:
                continue
            h = QLabel(
                f"<span style='color:{COLOR_HEX[color]};font-size:16px'>●</span> "
                f"<b style='color:{T.TEXT_PRIMARY};'>{color}</b>"
            )
            h.setStyleSheet("border:none;background:transparent;")
            right.addWidget(h)
            grid = QGridLayout()
            grid.setSpacing(8)
            for i, v in enumerate(sorted(by_color[color], key=lambda x: x.size)):
                grid.addWidget(SizeChip(v, user.id, self.del_variant, self.refresh_cb), i // 3, i % 3)
            grid.setColumnStretch(3, 1)
            right.addLayout(grid)
        right.addStretch()
        root.addLayout(right, 1)

    @safe
    def change_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "اختر صورة", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if path:
            services.set_image(self.user.id, self.p.id, path)
            self.refresh_cb()

    def edit(self):
        if ProductDialog(self.user, self.p, self).exec():
            self.refresh_cb()

    def add_stock(self):
        if StockDialog(self.user, self.p, self).exec():
            self.refresh_cb()

    @safe
    def del_variant(self, vid, size):
        if ask(self, f"حذف المقاس {size} نهائياً من هذا اللون؟"):
            services.delete_variant(self.user.id, vid)
            self.refresh_cb()

    @safe
    def delete(self):
        if ask(self, f"حذف الموديل «{self.p.name}»؟ (تبقى الفواتير السابقة كما هي)"):
            services.delete_product(self.user.id, self.p.id)
            self.refresh_cb()


class _InventoryWorker(QThread):
    loaded = Signal(list)
    failed = Signal(str)

    def run(self):
        try:
            self.loaded.emit(services.list_products(""))
        except Exception as e:
            self.failed.emit(str(e))


class InventoryPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self._loaded = False
        self._loading = False
        self._building = False
        self._shown_loader_once = False
        self._min_loader_ms = 0
        self._load_timer = QElapsedTimer()
        self._pending_prods = []
        self._build_idx = 0
        self._build_body = None
        self._build_layout = None
        self._build_gen = 0
        self._worker = None
        self._cards = []
        self._empty_widget = None
        lay = page_layout(self, "المخزون", "إدارة الموديلات والألوان والمقاسات والكميات المتاحة")
        bar = QHBoxLayout()
        bar.setSpacing(12)
        self.search = search_input("ابحث باسم الموديل...")
        self.search.textChanged.connect(lambda *_: self._apply_filter())
        bar.addWidget(self.search, 1)
        reload_btn = btn("تحديث", "flat2", icon_name="refresh-cw")
        bind(reload_btn, lambda: self.refresh(force=True))
        bar.addWidget(reload_btn)
        if user.role == ROLE_ADMIN:
            add = btn("إضافة موديل جديد", "primary", icon_name="plus")
            bind(add, self.add)
            bar.addWidget(add)
        lay.addLayout(bar)

        self._view_stack = QStackedWidget()
        # Index 0: Loading animation view (matches provided Lottie loader)
        loading_view = QWidget()
        lv = QVBoxLayout(loading_view)
        lv.setAlignment(Qt.AlignCenter)
        lv.setSpacing(16)
        self.loader = LoaderWidget(96, "#0857A0")
        loading_lbl = QLabel("جاري تحميل بيانات المخزون...")
        loading_lbl.setAlignment(Qt.AlignCenter)
        loading_lbl.setStyleSheet(f"font-size:15px;font-weight:600;color:{T.TEXT_SECONDARY};")
        lv.addWidget(self.loader, 0, Qt.AlignCenter)
        lv.addWidget(loading_lbl, 0, Qt.AlignCenter)
        self._view_stack.addWidget(loading_view)

        # Index 1: Loaded inventory cards scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self._view_stack.addWidget(self.scroll)
        lay.addWidget(self._view_stack, 1)

    def add(self):
        if ProductDialog(self.user, None, self).exec():
            self.refresh(force=True)

    def preload(self):
        """Fetch inventory once in the background at app launch (keeps first-visit loader)."""
        if self._loaded or self._loading:
            return
        self._loading = True
        self._worker = _InventoryWorker(self)
        self._worker.loaded.connect(self._on_preloaded)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_preloaded(self, prods):
        self._loading = False
        self._start_card_build(prods)

    def refresh(self, force=False):
        """Load inventory once per session (cached); hardware-adaptive loader while loading/building."""
        if force:
            self._build_gen += 1
            self._loading = True
            self._building = False
            self._min_loader_ms = 300
            self._load_timer.start()
            self._view_stack.setCurrentIndex(0)
            self._worker = _InventoryWorker(self)
            self._worker.loaded.connect(self._on_loaded)
            self._worker.failed.connect(self._on_failed)
            self._worker.start()
            return

        if not self._shown_loader_once:
            self._shown_loader_once = True
            self._min_loader_ms = 450
            self._load_timer.start()
            self._view_stack.setCurrentIndex(0)
            if not self._loaded and not self._loading and not self._building:
                self._loading = True
                self._worker = _InventoryWorker(self)
                self._worker.loaded.connect(self._on_loaded)
                self._worker.failed.connect(self._on_failed)
                self._worker.start()
            elif self._loaded and not self._building:
                self._schedule_reveal()
            return

        if self._loading or self._building:
            self._view_stack.setCurrentIndex(0)
            return
        if self._loaded:
            self._view_stack.setCurrentIndex(1)
            self._apply_filter()

    def _schedule_reveal(self):
        if not self._shown_loader_once:
            return
        elapsed = self._load_timer.elapsed() if self._load_timer.isValid() else self._min_loader_ms
        remaining = max(0, self._min_loader_ms - elapsed)
        if remaining > 0:
            QTimer.singleShot(remaining, self._finish_reveal)
        else:
            self._finish_reveal()

    def _finish_reveal(self):
        if self._loaded and not self._loading and not self._building:
            self._apply_filter()
            self._view_stack.setCurrentIndex(1)

    def _start_card_build(self, prods):
        """Build ProductCards incrementally in small batches so weak PCs stay responsive."""
        self._build_gen += 1
        gen = self._build_gen
        self._building = True
        self._loaded = False
        self._pending_prods = list(prods)
        self._build_idx = 0
        self._cards = []
        self._build_body = QWidget()
        self._build_body.setObjectName("page")
        self._build_layout = QVBoxLayout(self._build_body)
        self._build_layout.setContentsMargins(0, 0, 4, 0)
        self._build_layout.setSpacing(14)
        QTimer.singleShot(0, lambda: self._build_next_batch(gen))

    def _build_next_batch(self, gen, batch_size=6):
        if gen != self._build_gen:
            return
        reload_cb = lambda: self.refresh(force=True)
        end = min(len(self._pending_prods), self._build_idx + batch_size)
        for p in self._pending_prods[self._build_idx:end]:
            card = ProductCard(p, self.user, reload_cb)
            self._cards.append(card)
            self._build_layout.addWidget(card)
        self._build_idx = end
        if self._build_idx < len(self._pending_prods):
            QTimer.singleShot(0, lambda: self._build_next_batch(gen))
            return
        self._empty_widget = EmptyState("لا توجد موديلات مطابقة حالياً — أضف أول موديل من الزر بالأعلى", "package")
        self._build_layout.addWidget(self._empty_widget)
        self._build_layout.addStretch()
        self.scroll.setWidget(self._build_body)
        self._pending_prods = []
        self._building = False
        self._loaded = True
        self._apply_filter()
        self._schedule_reveal()

    def _on_loaded(self, prods):
        self._loading = False
        self._start_card_build(prods)

    def _on_failed(self, msg):
        self._loading = False
        self._view_stack.setCurrentIndex(1)
        from .widgets import warn
        warn(self, f"تعذر تحميل بيانات المخزون:\n{msg}", "خطأ")

    def _apply_filter(self):
        q = self.search.text().strip().lower()
        visible = 0
        for card in self._cards:
            show = (not q) or (q in (card.p.name or "").lower())
            card.setVisible(show)
            if show:
                visible += 1
        if self._empty_widget is not None:
            self._empty_widget.setVisible(visible == 0)


# ===================================================================== POS
class POSPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user, self.cart, self.products, self.cur = user, [], {}, None
        self.setObjectName("page")
        root = QHBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(16)

        # ---- RIGHT PANEL (in RTL): Products
        pc = Card()
        pl = QVBoxLayout(pc)
        pl.setContentsMargins(18, 18, 18, 18)
        pl.setSpacing(12)
        pl.addWidget(section_label("نقطة البيع — اختيار المنتجات", "shopping-cart", T.PRIMARY_BLUE))
        self.search = search_input("ابحث باسم الموديل...")
        self.search.textChanged.connect(lambda *_: self.load_products())
        pl.addWidget(self.search)
        self.plist = QListWidget()
        self.plist.setViewMode(QListView.IconMode)
        self.plist.setIconSize(QSize(96, 96))
        self.plist.setGridSize(QSize(148, 180))
        self.plist.setResizeMode(QListView.Adjust)
        self.plist.setMovement(QListView.Static)
        self.plist.setWordWrap(True)
        self.plist.setSpacing(4)
        self.plist.currentItemChanged.connect(lambda *_: self.select_product())
        pl.addWidget(self.plist, 1)

        sel_card = QFrame()
        sel_card.setObjectName("profileCard")
        sel = QHBoxLayout(sel_card)
        sel.setContentsMargins(12, 12, 12, 12)
        sel.setSpacing(12)
        self.img = QLabel()
        self.img.setFixedSize(96, 96)
        self.img.setAlignment(Qt.AlignCenter)
        self.img.setStyleSheet(f"background:{T.BG_CARD};border:1px solid {T.BORDER};border-radius:12px;")
        self.img.setPixmap(pixmap_for(None, 92))
        sel.addWidget(self.img)

        form = QGridLayout()
        form.setSpacing(8)
        self.pname = QLabel("اختر موديلاً")
        self.pname.setStyleSheet(f"font-weight:bold;font-size:15px;color:{T.TEXT_PRIMARY};border:none;background:transparent;")
        self.color, self.size = QComboBox(), QComboBox()
        self.qty = QSpinBox()
        self.qty.setRange(1, 1)
        self.color.currentIndexChanged.connect(lambda *_: self.on_color())
        self.size.currentIndexChanged.connect(lambda *_: self.on_size())
        self.add_btn = btn("أضف للفاتورة", "primary", icon_name="plus")
        bind(self.add_btn, self.add_to_cart)
        form.addWidget(self.pname, 0, 0, 1, 4)
        form.addWidget(QLabel("اللون"), 1, 0)
        form.addWidget(self.color, 1, 1)
        form.addWidget(QLabel("المقاس"), 1, 2)
        form.addWidget(self.size, 1, 3)
        form.addWidget(QLabel("الكمية"), 2, 0)
        form.addWidget(self.qty, 2, 1)
        form.addWidget(self.add_btn, 2, 2, 1, 2)
        sel.addLayout(form, 1)
        pl.addWidget(sel_card)
        root.addWidget(pc, 5)

        # ---- LEFT PANEL (in RTL): Current Invoice
        ic = Card()
        il = QVBoxLayout(ic)
        il.setContentsMargins(18, 18, 18, 18)
        il.setSpacing(12)
        inv_head = QHBoxLayout()
        inv_head.addWidget(section_label("الفاتورة الحالية", "receipt-text", T.ELECTRIC_PURPLE))
        inv_head.addStretch()
        seller_badge = QLabel(f"البائع: {user.name}")
        seller_badge.setStyleSheet(
            f"background:{T.BG_SECONDARY};color:{T.DEEP_INDIGO};border-radius:10px;"
            "padding:4px 10px;font-size:12px;font-weight:bold;border:none;"
        )
        inv_head.addWidget(seller_badge)
        il.addLayout(inv_head)

        self.table = make_table(["الموديل", "اللون", "المقاس", "الكمية", "الإجمالي", ""])
        self.table.setColumnWidth(5, 48)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Fixed)
        il.addWidget(self.table, 1)

        g = QGridLayout()
        g.setSpacing(8)
        self.discount, self.shipping, self.paid = QDoubleSpinBox(), QDoubleSpinBox(), QDoubleSpinBox()
        for sp in (self.discount, self.shipping, self.paid):
            sp.setRange(0, 10_000_000)
            sp.valueChanged.connect(lambda *_: self.totals())
        self.pay = QComboBox()
        self.pay.addItems(PAYMENTS)
        self.pay.currentTextChanged.connect(lambda *_: self.on_payment_changed())
        self.paid_lbl = QLabel("المدفوع")
        self.rem_lbl = QLabel("")
        self.rem_lbl.setStyleSheet(f"color:{T.DANGER_DARK};font-weight:bold;")
        self.cname, self.wa = QLineEdit(), QLineEdit()
        self.cname.setPlaceholderText("اسم العميل")
        self.wa.setPlaceholderText("رقم واتساب العميل")
        self.wa.textChanged.connect(lambda *_: self.on_wa_changed())
        g.addWidget(QLabel("الخصم"), 0, 0)
        g.addWidget(self.discount, 0, 1)
        g.addWidget(QLabel("الشحن"), 0, 2)
        g.addWidget(self.shipping, 0, 3)
        g.addWidget(QLabel("الدفع"), 1, 0)
        g.addWidget(self.pay, 1, 1, 1, 3)
        g.addWidget(self.paid_lbl, 2, 0)
        g.addWidget(self.paid, 2, 1)
        g.addWidget(self.rem_lbl, 2, 2, 1, 2)
        g.addWidget(self.cname, 3, 0, 1, 2)
        g.addWidget(self.wa, 3, 2, 1, 2)
        il.addLayout(g)

        loy_row = QHBoxLayout()
        self.loyalty_lbl = QLabel("")
        self.loyalty_lbl.setStyleSheet(f"color:{T.PRIMARY_BLUE};font-size:12px;font-weight:bold;")
        self.use_loyalty = QCheckBox("تطبيق خصم الولاء 20% (-100 نقطة)")
        self.use_loyalty.setStyleSheet(f"color:{T.SUCCESS_DARK};font-weight:bold;")
        self.use_loyalty.toggled.connect(lambda *_: self.totals())
        self.loyalty_lbl.setVisible(False)
        self.use_loyalty.setVisible(False)
        loy_row.addWidget(self.loyalty_lbl)
        loy_row.addStretch()
        loy_row.addWidget(self.use_loyalty)
        il.addLayout(loy_row)

        tot_box = QFrame()
        tot_box.setObjectName("totalCard")
        tlay = QHBoxLayout(tot_box)
        tlay.setContentsMargins(14, 10, 14, 10)
        self.sub_lbl = QLabel()
        self.sub_lbl.setStyleSheet(f"color:{T.TEXT_SECONDARY};font-weight:600;border:none;background:transparent;")
        self.total_lbl = QLabel()
        self.total_lbl.setStyleSheet(
            f"font-size:20px;font-weight:bold;color:{T.PRIMARY_BLUE};border:none;background:transparent;"
        )
        tlay.addWidget(self.sub_lbl)
        tlay.addStretch()
        tlay.addWidget(self.total_lbl)
        il.addWidget(tot_box)

        row = QHBoxLayout()
        row.setSpacing(10)
        clear = btn("مسح الفاتورة", "flat2", icon_name="trash-2")
        bind(clear, self.clear)
        done = btn("إتمام البيع", "primary", icon_name="circle-check", icon_size=18)
        done.setMinimumHeight(44)
        bind(done, self.complete)
        row.addWidget(clear)
        row.addWidget(done, 1)
        il.addLayout(row)
        root.addWidget(ic, 5)
        self.on_payment_changed()
        self.totals()

    # -- helpers
    def avail(self, pid, color, size):
        p = self.products.get(pid)
        v = next((x for x in p.variants if x.color == color and x.size == size), None) if p else None
        used = sum(c["qty"] for c in self.cart if (c["pid"], c["color"], c["size"]) == (pid, color, size))
        return (v.qty if v else 0) - used

    @safe
    def refresh(self):
        self.load_products()

    def load_products(self):
        keep = self.cur.id if self.cur else None
        self.plist.blockSignals(True)
        self.plist.clear()
        self.products = {}
        for p in services.list_products(self.search.text()):
            self.products[p.id] = p
            total = sum(v.qty for v in p.variants)
            it = QListWidgetItem(
                QIcon(pixmap_for(p.image, 96)),
                f"{p.name}\n{money(p.selling_price)}" + ("  (نفد)" if total <= 0 else ""),
            )
            it.setData(Qt.UserRole, p.id)
            self.plist.addItem(it)
            if p.id == keep:
                self.plist.setCurrentItem(it)
        self.plist.blockSignals(False)
        self.select_product()

    def select_product(self):
        it = self.plist.currentItem()
        self.cur = self.products.get(it.data(Qt.UserRole)) if it else None
        self.img.setPixmap(pixmap_for(self.cur.image if self.cur else None, 92))
        self.pname.setText(self.cur.name if self.cur else "اختر موديلاً")
        self.fill_colors()

    def fill_colors(self):
        self.color.blockSignals(True)
        prev = self.color.currentData()
        self.color.clear()
        if self.cur:
            for c in COLORS:
                if any(self.avail(self.cur.id, c, v.size) > 0 for v in self.cur.variants if v.color == c):
                    self.color.addItem(c, c)
        i = self.color.findData(prev)
        self.color.setCurrentIndex(i if i >= 0 else 0)
        self.color.blockSignals(False)
        self.on_color()

    def on_color(self):
        self.size.blockSignals(True)
        self.size.clear()
        c = self.color.currentData()
        if self.cur and c:
            for s in SIZES:
                n = self.avail(self.cur.id, c, s)
                if n > 0:
                    self.size.addItem(f"{s}  (متاح {n})", s)
        self.size.blockSignals(False)
        self.on_size()

    def on_size(self):
        n = self.avail(self.cur.id, self.color.currentData(), self.size.currentData()) \
            if self.cur and self.color.currentData() and self.size.currentData() else 0
        self.qty.setRange(1 if n else 0, max(n, 0))
        self.qty.setValue(1 if n else 0)
        self.add_btn.setEnabled(n > 0)

    @safe
    def add_to_cart(self):
        p, color, size, q = self.cur, self.color.currentData(), self.size.currentData(), self.qty.value()
        if not (p and color and size) or q <= 0 or q > self.avail(p.id, color, size):
            info(self, "اختر لوناً ومقاساً وكمية متاحة", "تنبيه")
            return
        for c in self.cart:
            if (c["pid"], c["color"], c["size"]) == (p.id, color, size):
                c["qty"] += q
                break
        else:
            self.cart.append(dict(pid=p.id, name=p.name, color=color, size=size, qty=q, price=p.selling_price))
        self.render_cart()
        self.fill_colors()

    def render_cart(self):
        fill(self.table, [(c["name"], c["color"], c["size"], c["qty"], money(c["price"] * c["qty"]), "")
                          for c in self.cart])
        for r in range(len(self.cart)):
            b = icon_btn("circle-x", "إزالة الصنف", "danger", 30, T.DANGER_DARK)
            b.clicked.connect(lambda *_, i=r: self.remove(i))
            self.table.setCellWidget(r, 5, b)
        self.totals()

    def remove(self, i):
        del self.cart[i]
        self.render_cart()
        self.fill_colors()

    def on_wa_changed(self):
        info_loy = services.get_customer_loyalty(self.wa.text())
        if not info_loy["whatsapp"]:
            self.loyalty_lbl.setVisible(False)
            self.use_loyalty.setChecked(False)
            self.use_loyalty.setVisible(False)
            return
        if info_loy["name"] and not self.cname.text().strip():
            self.cname.setText(info_loy["name"])
        pts = info_loy["points"]
        if info_loy["can_redeem"]:
            self.loyalty_lbl.setText(f"نقاط العميل: {pts} نقطة — مؤهل لخصم 20%!")
            self.loyalty_lbl.setStyleSheet(f"color:{T.SUCCESS_DARK};font-size:12px;font-weight:bold;")
            self.use_loyalty.setVisible(True)
        else:
            self.loyalty_lbl.setText(f"نقاط العميل: {pts} / 100 نقطة")
            self.loyalty_lbl.setStyleSheet(f"color:{T.PRIMARY_BLUE};font-size:12px;font-weight:600;")
            self.use_loyalty.setChecked(False)
            self.use_loyalty.setVisible(False)
        self.loyalty_lbl.setVisible(True)

    def on_payment_changed(self):
        deferred = self.pay.currentText() == "آجل / جزء منه"
        for w in (self.paid_lbl, self.paid, self.rem_lbl):
            w.setVisible(deferred)
        self.totals()

    def subtotal(self):
        return sum(c["price"] * c["qty"] for c in self.cart)

    def totals(self):
        sub = self.subtotal()
        loy_disc = round(sub * LOYALTY_DISCOUNT_PCT, 2) if self.use_loyalty.isChecked() else 0.0
        eff_disc = min(sub, self.discount.value() + loy_disc)
        total = sub - eff_disc + self.shipping.value()
        self.sub_lbl.setText(f"الفرعي: {money(sub)}")
        self.total_lbl.setText(f"الإجمالي: {money(total)}")
        if self.pay.currentText() == "آجل / جزء منه":
            rem = max(0.0, total - self.paid.value())
            self.rem_lbl.setText(f"المتبقي: {money(rem)}")

    def clear(self):
        self.cart = []
        self.discount.setValue(0)
        self.shipping.setValue(0)
        self.paid.setValue(0)
        self.use_loyalty.setChecked(False)
        self.cname.clear()
        self.wa.clear()
        self.render_cart()
        self.fill_colors()

    @safe
    def complete(self):
        items = [(c["pid"], c["color"], c["size"], c["qty"]) for c in self.cart]
        paid = self.paid.value() if self.pay.currentText() == "آجل / جزء منه" else None
        used_loy = self.use_loyalty.isChecked()
        loy_disc = round(self.subtotal() * LOYALTY_DISCOUNT_PCT, 2) if used_loy else 0.0
        iid = services.create_sale(
            self.user.id, items, self.discount.value(), self.shipping.value(),
            self.pay.currentText(), self.cname.text(), self.wa.text(), paid,
            use_loyalty_discount=used_loy,
        )
        inv = services.get_invoice(iid)
        if inv.get("whatsapp") and (used_loy or inv.get("loyalty_points", 0) >= 100):
            try:
                services.send_whatsapp_api(
                    inv["whatsapp"],
                    services.loyalty_whatsapp_message(inv["customer"], inv["loyalty_points"],
                                                      redeemed=used_loy, discount_amount=loy_disc),
                )
            except Exception:
                pass
        self.clear()
        self.load_products()
        InvoiceDialog(inv, self, loyalty_redeemed=used_loy, loyalty_disc=loy_disc).exec()

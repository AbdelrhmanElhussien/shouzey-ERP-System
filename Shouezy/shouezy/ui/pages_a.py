"""Dashboard, Inventory and POS pages."""
from datetime import date, datetime

from PySide6.QtCore import QLocale, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QCalendarWidget, QComboBox, QDialog, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QListView, QListWidget, QListWidgetItem, QPushButton,
                               QScrollArea, QSpinBox, QVBoxLayout, QWidget)

from .. import services
from ..config import COLOR_HEX, COLORS, LOW_STOCK, PAYMENTS, ROLE_ADMIN, SIZES
from .dialogs import DailyDeductionDialog, FollowUpDialog, InvoiceDialog, ProductDialog, StockDialog
from .widgets import (Card, StatCard, ask, bind, btn, fill, info, make_table, money, muted, pixmap_for, safe,
                      selected_id, title_label)


def page_layout(page, title):
    page.setObjectName("page")
    lay = QVBoxLayout(page)
    lay.setContentsMargins(24, 24, 24, 24)
    lay.setSpacing(16)
    lay.addWidget(title_label(title))
    return lay


# ===================================================================== Dashboard
class Dashboard(QWidget):
    data_reset = Signal()

    def __init__(self, user):
        super().__init__()
        self.user = user
        self.admin = user.role == ROLE_ADMIN
        lay = page_layout(self, "لوحة التحكم")
        hbar = QHBoxLayout()
        clock_card = Card()
        clock_card.setStyleSheet(
            "QFrame#card{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #181822,stop:1 #2A2236);"
            "border-radius:16px;}"
        )
        clay = QHBoxLayout(clock_card)
        clay.setContentsMargins(18, 10, 18, 10)
        clay.setSpacing(14)
        self.clock_lbl = QLabel()
        self.clock_lbl.setStyleSheet("color:#FF6B9D;font-size:20px;font-weight:bold;")
        self.date_lbl = QLabel()
        self.date_lbl.setStyleSheet("color:#E6E7EE;font-size:14px;")
        cal_btn = btn("📅 النتيجة", "flat2")
        cal_btn.setStyleSheet(
            "background:#2E2B3F;color:white;border-radius:10px;padding:6px 14px;font-weight:bold;"
        )
        bind(cal_btn, self.open_calendar)
        clay.addWidget(self.clock_lbl)
        clay.addWidget(self.date_lbl)
        clay.addWidget(cal_btn)
        hbar.addWidget(clock_card)
        hbar.addStretch()
        if self.admin:
            ded_btn = btn("💸 تسجيل الخصم اليومي من الربح", "flat2")
            bind(ded_btn, self.open_daily_deduction)
            reset_btn = btn("🗑️ مسح كل البيانات للتجربة", "danger")
            bind(reset_btn, self.reset_data)
            hbar.addWidget(ded_btn)
            hbar.addWidget(reset_btn)
        lay.addLayout(hbar)
        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self.update_clock)
        self._clock_timer.start(1000)
        self.update_clock()
        self.ded_banner = QFrame()
        self.ded_banner.setStyleSheet("background:#FFF4E5;border:1px solid #FFD599;border-radius:12px;")
        dlay = QHBoxLayout(self.ded_banner)
        dlay.setContentsMargins(14, 10, 14, 10)
        dlbl = QLabel("🕙 الساعة 10 مساءً أو بعدها: يرجى إدخال الخصم اليومي من الربح (إيجار / كهرباء / جمعية ...)")
        dlbl.setStyleSheet("color:#B25E09;font-weight:bold;")
        dbtn = btn("💸 إدخال الخصم الآن")
        bind(dbtn, self.open_daily_deduction)
        dlay.addWidget(dlbl, 1)
        dlay.addWidget(dbtn)
        self.ded_banner.setVisible(False)
        lay.addWidget(self.ded_banner)
        self.fu_banner = QFrame()
        self.fu_banner.setStyleSheet("background:#E8F4FD;border:1px solid #90CAF9;border-radius:12px;")
        flay = QHBoxLayout(self.fu_banner)
        flay.setContentsMargins(14, 10, 14, 10)
        self.fu_lbl = QLabel()
        self.fu_lbl.setStyleSheet("color:#0D47A1;font-weight:bold;")
        fbtn = btn("💬 إرسال رسائل المتابعة")
        bind(fbtn, self.open_followups)
        flay.addWidget(self.fu_lbl, 1)
        flay.addWidget(fbtn)
        self.fu_banner.setVisible(False)
        lay.addWidget(self.fu_banner)
        self.rent_banner = QLabel()
        self.rent_banner.setVisible(False)
        lay.addWidget(self.rent_banner)
        row = QHBoxLayout()
        row.setSpacing(14)
        specs = [("today", "مبيعات اليوم", "#FF2E63"), ("month", "مبيعات الشهر", "#6C5CE7"),
                 ("shipping", "الشحن (الشهر)", "#636E72"), ("items", "القطع المباعة (الشهر)", "#0984E3")]
        if self.admin:
            specs += [("profit", "صافي الربح (الشهر)", "#00C896"), ("returns", "المرتجعات (الشهر)", "#FF8A00")]
        self.cards = {}
        for key, title, color in specs:
            c = StatCard(title, color)
            self.cards[key] = c
            row.addWidget(c)
        lay.addLayout(row)
        if self.admin:
            drow = QHBoxLayout()
            drow.setSpacing(14)
            for key, title, color in (
                ("payables", "عليك للتجار", "#FF2E63"),
                ("receivables", "ليك عند العملاء", "#0984E3"),
            ):
                c = StatCard(title, color)
                self.cards[key] = c
                drow.addWidget(c)
            lay.addLayout(drow)
        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        c1 = Card()
        l1 = QVBoxLayout(c1)
        l1.setContentsMargins(16, 16, 16, 16)
        l1.addWidget(QLabel("<b>⚠️ تنبيهات المخزون (كمية 5 أو أقل)</b>"))
        self.low = make_table(["الموديل", "اللون", "المقاس", "الكمية"])
        l1.addWidget(self.low)
        bottom.addWidget(c1, 3)
        if self.admin:
            c2 = Card()
            l2 = QVBoxLayout(c2)
            l2.setContentsMargins(16, 16, 16, 16)
            l2.addWidget(QLabel("<b>🏆 المبيعات حسب الموظف (الشهر)</b>"))
            self.emp = make_table(["الموظف", "عدد الفواتير", "المبيعات"])
            l2.addWidget(self.emp)
            bottom.addWidget(c2, 2)
        lay.addLayout(bottom, 1)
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
            self.cards["profit"].set(money(rm["net_profit"]), danger=rm["net_profit"] < 0)
            self.cards["returns"].set(money(rm["returns"]))
            debts = services.debts_summary()
            self.cards["payables"].set(money(debts["payables"]))
            self.cards["receivables"].set(money(debts["receivables"]))
            fill(self.emp, [(n, v[0], money(v[1])) for n, v in rm["by_emp"]])
        fill(self.low, [(x["name"], x["color"], x["size"], x["qty"]) for x in services.low_stock()])
        rem = services.rent_reminder(today) if self.admin else None
        if rem:
            d = rem["days_left"]
            amt = f" ({money(rem['amount'])})" if rem["amount"] > 0 else ""
            if d == 0:
                self.rent_banner.setText(f"🔔 النهاردة معاد الدفع — الإيجار الشهري{amt}")
                self.rent_banner.setStyleSheet("background:#FFE5EA;color:#D6254F;border:1px solid #FF9DB3;border-radius:12px;padding:10px 14px;font-weight:bold;")
            else:
                self.rent_banner.setText(f"🔔 تذكير الإيجار: باقي {d} يوم على معاد الدفع ({rem['due'].strftime('%Y-%m-%d')}){amt}")
                bg, fg, bd = ("#FFF4E5", "#B25E09", "#FFD599") if d <= 3 else ("#EEF0F8", "#1F2330", "#DDE0EA")
                self.rent_banner.setStyleSheet(f"background:{bg};color:{fg};border:1px solid {bd};border-radius:12px;padding:10px 14px;font-weight:bold;")
            self.rent_banner.setVisible(True)
        else:
            self.rent_banner.setVisible(False)
        self.check_daily_alert()

    def check_daily_alert(self):
        self.ded_banner.setVisible(self.admin and services.needs_daily_deduction_alert())
        services.process_auto_followups(self.user.id, 12)
        due = services.due_followups(12)
        if due:
            self.fu_lbl.setText(f"💬 يوجد {len(due)} عميل مرّ 12 ساعة على استلامهم الفاتورة — جاهزون لرسالة متابعة الرضا والطلبات")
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
        self.clock_lbl.setText(f"🕒 {h:02d}:{now.minute:02d}:{now.second:02d} {ampm}")
        self.date_lbl.setText(f"{days[now.weekday()]}، {now.day} {months[now.month - 1]} {now.year}")

    def open_calendar(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("📅 النتيجة")
        dlg.setMinimumSize(400, 340)
        lay = QVBoxLayout(dlg)
        cal = QCalendarWidget()
        cal.setLocale(QLocale(QLocale.Arabic, QLocale.Egypt))
        cal.setGridVisible(True)
        cal.setStyleSheet(
            "QCalendarWidget QWidget#qt_calendar_navigationbar{background:#FF2E63;color:white;border-radius:8px;}"
            "QCalendarWidget QToolButton{color:white;font-weight:bold;background:transparent;padding:6px;}"
            "QCalendarWidget QAbstractItemView:enabled{selection-background-color:#FF2E63;selection-color:white;}"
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
        lay.setContentsMargins(8, 4, 8, 4)
        lay.setSpacing(4)
        lbl = QLabel(f"مقاس {v.size}")
        lbl.setMinimumWidth(56)
        self.spin = QSpinBox()
        self.spin.setRange(0, 99999)
        self.spin.setButtonSymbols(QSpinBox.NoButtons)
        self.spin.setAlignment(Qt.AlignCenter)
        self.spin.setFixedWidth(64)
        self.spin.setKeyboardTracking(False)
        self.spin.setValue(v.qty)
        minus, plus, rm = btn("−", "mini"), btn("+", "mini"), btn("🗑", "mini")
        for b in (minus, plus, rm):
            b.setFixedSize(28, 28)
        minus.clicked.connect(lambda *_: self.spin.setValue(self.spin.value() - 1))
        plus.clicked.connect(lambda *_: self.spin.setValue(self.spin.value() + 1))
        rm.clicked.connect(lambda *_: on_delete(self.vid, v.size))
        for w in (lbl, minus, self.spin, plus, rm):
            lay.addWidget(w)
        self.spin.valueChanged.connect(self.changed)
        self.paint(v.qty)

    def paint(self, q):
        bg, bd = ("#FFE5EA", "#FF9DB3") if q <= LOW_STOCK else ("#F6F7FB", "#E3E5EE")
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
        img = QLabel()
        img.setPixmap(pixmap_for(product.image, 130))
        img.setFixedSize(130, 130)
        chg = btn("تغيير الصورة", "flat2")
        bind(chg, self.change_image)
        left.addWidget(img)
        left.addWidget(chg)
        left.addStretch()
        root.addLayout(left)
        right = QVBoxLayout()
        head = QHBoxLayout()
        name = QLabel(product.name)
        name.setStyleSheet("font-size:18px;font-weight:bold;")
        price = f"البيع: {money(product.selling_price)}"
        if admin:
            price += f"  |  الشراء: {money(product.purchase_price)}"
        total = sum(v.qty for v in product.variants)
        head.addWidget(name)
        head.addWidget(muted(price))
        head.addWidget(muted(f"إجمالي القطع: {total}"))
        head.addStretch()
        e, a = btn("✏️ تعديل", "flat2"), btn("➕ ألوان / مقاسات", "flat2")
        bind(e, self.edit)
        bind(a, self.add_stock)
        head.addWidget(e)
        head.addWidget(a)
        if admin:
            d = btn("حذف الموديل", "danger")
            bind(d, self.delete)
            head.addWidget(d)
        right.addLayout(head)
        by_color = {}
        for v in product.variants:
            by_color.setdefault(v.color, []).append(v)
        if not by_color:
            right.addWidget(muted("لا توجد كميات - استخدم «ألوان / مقاسات» لإضافتها"))
        for color in COLORS:
            if color not in by_color:
                continue
            h = QLabel(f"<span style='color:{COLOR_HEX[color]};font-size:18px'>●</span> <b>{color}</b>")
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
        from PySide6.QtWidgets import QFileDialog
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


class InventoryPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        lay = page_layout(self, "المخزون")
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍 ابحث باسم الموديل...")
        self.search.textChanged.connect(lambda *_: self.refresh())
        bar.addWidget(self.search, 1)
        if user.role == ROLE_ADMIN:
            add = btn("➕ إضافة موديل جديد")
            bind(add, self.add)
            bar.addWidget(add)
        lay.addLayout(bar)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        lay.addWidget(self.scroll, 1)

    def add(self):
        if ProductDialog(self.user, None, self).exec():
            self.refresh()

    @safe
    def refresh(self):
        body = QWidget()
        body.setObjectName("page")
        v = QVBoxLayout(body)
        v.setSpacing(14)
        prods = services.list_products(self.search.text())
        for p in prods:
            v.addWidget(ProductCard(p, self.user, self.refresh))
        if not prods:
            v.addWidget(muted("لا توجد موديلات. أضف أول موديل من الزر بالأعلى."))
        v.addStretch()
        self.scroll.setWidget(body)


# ===================================================================== POS
class POSPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user, self.cart, self.products, self.cur = user, [], {}, None
        self.setObjectName("page")
        root = QHBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)
        # ---- products card
        pc = Card()
        pl = QVBoxLayout(pc)
        pl.setContentsMargins(16, 16, 16, 16)
        pl.addWidget(title_label("نقطة البيع"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍 ابحث باسم الموديل...")
        self.search.textChanged.connect(lambda *_: self.load_products())
        pl.addWidget(self.search)
        self.plist = QListWidget()
        self.plist.setViewMode(QListView.IconMode)
        self.plist.setIconSize(QSize(100, 100))
        self.plist.setGridSize(QSize(140, 175))
        self.plist.setResizeMode(QListView.Adjust)
        self.plist.setMovement(QListView.Static)
        self.plist.setWordWrap(True)
        self.plist.setSpacing(4)
        self.plist.currentItemChanged.connect(lambda *_: self.select_product())
        pl.addWidget(self.plist, 1)
        sel = QHBoxLayout()
        self.img = QLabel()
        self.img.setFixedSize(110, 110)
        self.img.setPixmap(pixmap_for(None, 110))
        sel.addWidget(self.img)
        form = QGridLayout()
        self.pname = QLabel("اختر موديلاً")
        self.pname.setStyleSheet("font-weight:bold;font-size:16px;")
        self.color, self.size = QComboBox(), QComboBox()
        self.qty = QSpinBox()
        self.qty.setRange(1, 1)
        self.color.currentIndexChanged.connect(lambda *_: self.on_color())
        self.size.currentIndexChanged.connect(lambda *_: self.on_size())
        self.add_btn = btn("➕ أضف للفاتورة")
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
        pl.addLayout(sel)
        root.addWidget(pc, 5)
        # ---- invoice card
        ic = Card()
        il = QVBoxLayout(ic)
        il.setContentsMargins(16, 16, 16, 16)
        inv_head = QHBoxLayout()
        inv_head.addWidget(QLabel("<b>🧾 الفاتورة الحالية</b>"))
        inv_head.addStretch()
        inv_head.addWidget(muted(f"البائع: {user.name}"))
        il.addLayout(inv_head)
        self.table = make_table(["الموديل", "اللون", "المقاس", "الكمية", "الإجمالي", ""])
        self.table.setColumnWidth(5, 50)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Fixed)
        il.addWidget(self.table, 1)
        g = QGridLayout()
        self.discount, self.shipping, self.paid = QDoubleSpinBox(), QDoubleSpinBox(), QDoubleSpinBox()
        for sp in (self.discount, self.shipping, self.paid):
            sp.setRange(0, 10_000_000)
            sp.valueChanged.connect(lambda *_: self.totals())
        self.pay = QComboBox()
        self.pay.addItems(PAYMENTS)
        self.pay.currentTextChanged.connect(lambda *_: self.on_payment_changed())
        self.paid_lbl = QLabel("المدفوع")
        self.rem_lbl = QLabel("")
        self.rem_lbl.setStyleSheet("color:#D6254F;font-weight:bold;")
        self.cname, self.wa = QLineEdit(), QLineEdit()
        self.cname.setPlaceholderText("اسم العميل")
        self.wa.setPlaceholderText("رقم واتساب العميل")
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
        self.sub_lbl = QLabel()
        self.total_lbl = QLabel()
        self.total_lbl.setStyleSheet("font-size:22px;font-weight:bold;color:#FF2E63;")
        il.addWidget(self.sub_lbl)
        il.addWidget(self.total_lbl)
        row = QHBoxLayout()
        clear = btn("مسح", "flat2")
        bind(clear, self.clear)
        done = btn("✅ إتمام البيع")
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
            it = QListWidgetItem(QIcon(pixmap_for(p.image, 100)),
                                 f"{p.name}\n{money(p.selling_price)}" + ("  (نفد)" if total <= 0 else ""))
            it.setData(Qt.UserRole, p.id)
            self.plist.addItem(it)
            if p.id == keep:
                self.plist.setCurrentItem(it)
        self.plist.blockSignals(False)
        self.select_product()

    def select_product(self):
        it = self.plist.currentItem()
        self.cur = self.products.get(it.data(Qt.UserRole)) if it else None
        self.img.setPixmap(pixmap_for(self.cur.image if self.cur else None, 110))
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
            b = btn("✕", "danger")
            b.clicked.connect(lambda *_, i=r: self.remove(i))
            self.table.setCellWidget(r, 5, b)
        self.totals()

    def remove(self, i):
        del self.cart[i]
        self.render_cart()
        self.fill_colors()

    def on_payment_changed(self):
        deferred = self.pay.currentText() == "آجل / جزء منه"
        for w in (self.paid_lbl, self.paid, self.rem_lbl):
            w.setVisible(deferred)
        self.totals()

    def subtotal(self):
        return sum(c["price"] * c["qty"] for c in self.cart)

    def totals(self):
        sub = self.subtotal()
        total = sub - self.discount.value() + self.shipping.value()
        self.sub_lbl.setText(f"الإجمالي الفرعي: {money(sub)}")
        self.total_lbl.setText(f"الإجمالي: {money(total)}")
        if self.pay.currentText() == "آجل / جزء منه":
            rem = max(0.0, total - self.paid.value())
            self.rem_lbl.setText(f"المتبقي: {money(rem)}")

    def clear(self):
        self.cart = []
        self.discount.setValue(0)
        self.shipping.setValue(0)
        self.paid.setValue(0)
        self.cname.clear()
        self.wa.clear()
        self.render_cart()
        self.fill_colors()

    @safe
    def complete(self):
        items = [(c["pid"], c["color"], c["size"], c["qty"]) for c in self.cart]
        paid = self.paid.value() if self.pay.currentText() == "آجل / جزء منه" else None
        iid = services.create_sale(self.user.id, items, self.discount.value(), self.shipping.value(),
                                   self.pay.currentText(), self.cname.text(), self.wa.text(), paid)
        inv = services.get_invoice(iid)
        self.clear()
        self.load_products()
        InvoiceDialog(inv, self).exec()

"""Sales, Returns, Expenses, Reports, Employees, Activity, Settings pages."""
import calendar
from datetime import date, timedelta

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QDateEdit, QDoubleSpinBox, QFileDialog, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from .. import services
from ..config import BACKUPS, EXPENSE_CATS, LOCAL_BACKUPS, ROLE_ADMIN, ROLE_LABELS
from .dialogs import DailyDeductionDialog, InvoiceDialog, MerchantDebtsDialog, UserDialog
from .pages_a import page_layout
from .widgets import (Card, StatCard, ask, ask_qty, bind, btn, dtstr, fill, info, make_table, money, muted, safe,
                      selected_id)


def _qdate(d):
    return QDate(d.year, d.month, d.day)


def _pydate(qd):
    return date(qd.year(), qd.month(), qd.day())


INV_HEADERS = ["رقم الفاتورة", "التاريخ", "البائع", "العميل", "الدفع", "الإجمالي", "المتبقي", "الحالة", ""]


def inv_rows(invs):
    return [(i["number"], dtstr(i["date"]), i["seller"], i["customer"], i["payment"], money(i["total"]),
             money(i.get("remaining", 0)), i["status"], "") for i in invs]


# =========================================================== Sales & Returns
class SalesPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user, self.iid = user, None
        lay = page_layout(self, "الفواتير والمرتجعات")
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍 رقم الفاتورة / اسم العميل / واتساب")
        self.period = QComboBox()
        for k, t in (("14days", "آخر 14 يوم"), ("today", "اليوم"), ("month", "هذا الشهر"), ("all", "كل الفترات")):
            self.period.addItem(t, k)
        self.emp = QComboBox()
        self.emp.addItem("كل الموظفين", None)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.period)
        if user.role == ROLE_ADMIN:
            bar.addWidget(self.emp)
        details = btn("عرض التفاصيل")
        bind(details, self.show_details)
        bar.addWidget(details)
        lay.addLayout(bar)
        self.table = make_table(INV_HEADERS)
        self.table.doubleClicked.connect(lambda *_: self.show_details())
        self.table.itemSelectionChanged.connect(lambda: self.pick())
        lay.addWidget(self.table, 2)
        self.sum = muted("")
        lay.addWidget(self.sum)
        lay.addWidget(QLabel("<b>أصناف الفاتورة المحددة (للمرتجع الجزئي أو الكلي)</b>"))
        self.items = make_table(["الموديل", "اللون", "المقاس", "المباع", "المرتجع", "المتاح", "السعر", ""])
        lay.addWidget(self.items, 1)
        self.whole = btn("↩️ إرجاع الفاتورة بالكامل", "danger")
        bind(self.whole, self.return_all)
        lay.addWidget(self.whole)
        self.search.textChanged.connect(lambda *_: self.load())
        self.period.currentIndexChanged.connect(lambda *_: self.load())
        self.emp.currentIndexChanged.connect(lambda *_: self.load())

    @safe
    def refresh(self):
        if self.user.role == ROLE_ADMIN:
            self.emp.blockSignals(True)
            cur = self.emp.currentData()
            self.emp.clear()
            self.emp.addItem("كل الموظفين", None)
            for u in services.list_users():
                self.emp.addItem(u.name, u.id)
            self.emp.setCurrentIndex(max(0, self.emp.findData(cur)))
            self.emp.blockSignals(False)
        self.load()

    @safe
    def load(self):
        keep = self.iid
        invs = services.list_invoices(self.search.text(), self.emp.currentData(), self.period.currentData())
        fill(self.table, inv_rows(invs), [i["id"] for i in invs])
        for r, i in enumerate(invs):
            b = btn("↩️ مرتجع", "danger")
            b.setEnabled(i["status"] != "مرتجعة بالكامل")
            b.clicked.connect(lambda *_, inv=i: self.quick_return(inv))
            self.table.setCellWidget(r, 8, b)
            if i["id"] == keep:
                self.table.selectRow(r)
        if not any(i["id"] == keep for i in invs):
            self.iid = None
            self.items.setRowCount(0)
        self.sum.setText(f"عدد الفواتير: {len(invs)}  |  إجمالي: {money(sum(i['total'] for i in invs))}")

    @safe
    def show_details(self):
        iid = selected_id(self.table)
        if iid:
            InvoiceDialog(services.get_invoice(iid), self).exec()

    @safe
    def pick(self):
        self.iid = selected_id(self.table)
        self.render_items()

    def render_items(self):
        self.items.setRowCount(0)
        if not self.iid:
            return
        data = services.get_invoice(self.iid)
        its = data["items"]
        fill(self.items, [(x["name"], x["color"], x["size"], x["qty"], x["returned"], x["qty"] - x["returned"],
                           money(x["price"]), "") for x in its])
        for r, x in enumerate(its):
            b = btn("إرجاع", "flat2")
            b.setEnabled(x["qty"] - x["returned"] > 0)
            b.clicked.connect(lambda *_, it=x: self.return_one(it))
            self.items.setCellWidget(r, 7, b)

    @safe
    def return_one(self, it):
        avail = it["qty"] - it["returned"]
        q = ask_qty(self, "إرجاع صنف", f"{it['name']} ({it['color']} - {it['size']})\nالكمية المراد إرجاعها:", avail)
        if q:
            amount = services.return_item(self.user.id, it["id"], q)
            info(self, f"تم الإرجاع وإعادة الكمية للمخزون.\nالمبلغ المخصوم من المبيعات: {money(amount)}")
            self.load()
            self.render_items()

    @safe
    def quick_return(self, inv):
        if ask(self, f"إرجاع كل الأصناف المتبقية في الفاتورة {inv['number']}؟"):
            amount = services.return_invoice(self.user.id, inv["id"])
            info(self, f"تم إرجاع الفاتورة.\nالمبلغ المخصوم من المبيعات: {money(amount)}")
            self.iid = inv["id"]
            self.load()
            self.render_items()

    @safe
    def return_all(self):
        if not self.iid:
            info(self, "اختر فاتورة أولاً", "تنبيه")
            return
        if ask(self, "إرجاع كل الأصناف المتبقية في هذه الفاتورة؟"):
            amount = services.return_invoice(self.user.id, self.iid)
            info(self, f"تم إرجاع الفاتورة.\nالمبلغ المخصوم من المبيعات: {money(amount)}")
            self.load()
            self.render_items()


# ===================================================================== Expenses
class ExpensesPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        lay = page_layout(self, "المصروفات")
        card = Card()
        row = QHBoxLayout(card)
        row.setContentsMargins(16, 16, 16, 16)
        self.cat = QComboBox()
        self.cat.addItems(EXPENSE_CATS)
        self.amount = QDoubleSpinBox()
        self.amount.setRange(0, 100_000_000)
        self.amount.setDecimals(2)
        self.day = QDateEdit(QDate.currentDate())
        self.day.setCalendarPopup(True)
        self.note = QLineEdit()
        self.note.setPlaceholderText("ملاحظة (اختياري)")
        add = btn("➕ تسجيل مصروف")
        bind(add, self.add)
        for w in (self.cat, self.amount, self.day):
            row.addWidget(w)
        row.addWidget(self.note, 1)
        row.addWidget(add)
        lay.addWidget(card)
        rent_card = Card()
        rrow = QHBoxLayout(rent_card)
        rrow.setContentsMargins(16, 12, 16, 12)
        rrow.addWidget(QLabel("<b>🔔 تذكير الإيجار الشهري:</b>"))
        rrow.addWidget(QLabel("يوم الدفع"))
        self.rent_day = QSpinBox()
        self.rent_day.setRange(1, 31)
        self.rent_amt = QDoubleSpinBox()
        self.rent_amt.setRange(0, 100_000_000)
        self.rent_amt.setDecimals(2)
        save_rent = btn("حفظ المعاد", "flat2")
        bind(save_rent, self.save_rent)
        rrow.addWidget(self.rent_day)
        rrow.addWidget(QLabel("المبلغ"))
        rrow.addWidget(self.rent_amt)
        rrow.addWidget(save_rent)
        rrow.addStretch()
        add_ded = btn("💸 إضافة خصم يومي من الربح")
        bind(add_ded, self.add_daily_deduction)
        rrow.addWidget(add_ded)
        lay.addWidget(rent_card)
        fbar = QHBoxLayout()
        self.period = QComboBox()
        for k, t in (("month", "هذا الشهر"), ("3months", "آخر 3 شهور"), ("all", "كل الفترات")):
            self.period.addItem(t, k)
        self.period.currentIndexChanged.connect(lambda *_: self.load())
        purge = btn("🗑️ مسح مصاريف أقدم من 3 شهور", "danger")
        bind(purge, self.purge)
        fbar.addWidget(QLabel("عرض:"))
        fbar.addWidget(self.period)
        fbar.addStretch()
        fbar.addWidget(purge)
        lay.addLayout(fbar)
        self.table = make_table(["التصنيف", "المبلغ", "التاريخ", "ملاحظة", "سجّله"])
        lay.addWidget(self.table, 1)
        foot = QHBoxLayout()
        self.total = QLabel()
        self.total.setStyleSheet("font-weight:bold;font-size:16px;")
        rm = btn("حذف المحدد", "danger")
        bind(rm, self.delete)
        foot.addWidget(self.total, 1)
        foot.addWidget(rm)
        lay.addLayout(foot)

        lay.addWidget(QLabel("<b>💸 سجل الخصومات اليومية من الربح (إيجار / كهرباء / جمعية ...)</b>"))
        self.ded_table = make_table(["التاريخ", "المبلغ المخصوم", "الغرض", "ملاحظة", "المدير"])
        lay.addWidget(self.ded_table, 1)
        dfoot = QHBoxLayout()
        self.ded_total = QLabel()
        self.ded_total.setStyleSheet("font-weight:bold;font-size:15px;color:#FF2E63;")
        drm = btn("حذف الخصم المحدد", "danger")
        bind(drm, self.delete_deduction)
        dfoot.addWidget(self.ded_total, 1)
        dfoot.addWidget(drm)
        lay.addLayout(dfoot)

    @safe
    def refresh(self):
        day, amt = services.get_rent_schedule()
        if day:
            self.rent_day.setValue(day)
            self.rent_amt.setValue(amt)
        self.load()

    @safe
    def load(self):
        today = date.today()
        p = self.period.currentData()
        start = None
        if p == "month":
            start = today.replace(day=1)
        elif p == "3months":
            m = today.month - 3
            y = today.year + (m - 1) // 12
            m = (m - 1) % 12 + 1
            start = date(y, m, min(today.day, calendar.monthrange(y, m)[1]))
        ex = services.list_expenses(start=start, end=today if start else None)
        fill(self.table, [(e["category"], money(e["amount"]), e["date"].strftime("%Y-%m-%d"), e["note"], e["user"])
                          for e in ex], [e["id"] for e in ex])
        self.total.setText(f"إجمالي المصروفات: {money(sum(e['amount'] for e in ex))}")
        deds = services.list_daily_deductions(start=start, end=today if start else None)
        fill(self.ded_table, [(d["date"].strftime("%Y-%m-%d"), money(d["amount"]), d["purpose"], d["note"], d["user"])
                              for d in deds], [d["id"] for d in deds])
        self.ded_total.setText(f"إجمالي الخصومات اليومية: {money(sum(d['amount'] for d in deds))}")

    @safe
    def add_daily_deduction(self):
        if DailyDeductionDialog(self.user, self).exec():
            self.load()

    @safe
    def delete_deduction(self):
        did = selected_id(self.ded_table)
        if did and ask(self, "حذف هذا الخصم اليومي؟"):
            services.delete_daily_deduction(self.user.id, did)
            self.load()

    @safe
    def save_rent(self):
        services.set_rent_schedule(self.user.id, self.rent_day.value(), self.rent_amt.value())
        info(self, "تم حفظ معاد الإيجار الشهري بنجاح")

    @safe
    def purge(self):
        if ask(self, "حذف جميع المصروفات الأقدم من 3 شهور نهائياً من قاعدة البيانات؟"):
            n = services.purge_old_expenses(self.user.id, 3)
            info(self, f"تم حذف {n} مصروف من قاعدة البيانات")
            self.load()

    @safe
    def add(self):
        services.add_expense(self.user.id, self.cat.currentText(), self.amount.value(), _pydate(self.day.date()),
                             self.note.text())
        self.amount.setValue(0)
        self.note.clear()
        self.refresh()

    @safe
    def delete(self):
        eid = selected_id(self.table)
        if eid and ask(self, "حذف هذا المصروف؟"):
            services.delete_expense(self.user.id, eid)
            self.refresh()


# ===================================================================== Reports
class ReportsPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        lay = page_layout(self, "التقارير والأرباح")
        bar = QHBoxLayout()
        today = date.today()
        self.a = QDateEdit(_qdate(today.replace(day=1)))
        self.b = QDateEdit(_qdate(today))
        for d in (self.a, self.b):
            d.setCalendarPopup(True)
        go = btn("عرض التقرير")
        bind(go, self.refresh)
        wa_copy = btn("📋 نسخ تقرير النهاردة للواتساب", "flat2")
        bind(wa_copy, self.copy_daily_whatsapp)
        debts_btn = btn("📒 ديون التجار", "flat2")
        bind(debts_btn, self.open_debts)
        for w in (QLabel("من"), self.a, QLabel("إلى"), self.b, go):
            bar.addWidget(w)
        bar.addStretch()
        bar.addWidget(debts_btn)
        bar.addWidget(wa_copy)
        lay.addLayout(bar)
        row = QHBoxLayout()
        row.setSpacing(14)
        self.cards = {}
        for k, t, c in (("sales", "إجمالي المبيعات", "#6C5CE7"), ("net_sales", "صافي المبيعات", "#0984E3"),
                        ("shipping", "الشحن", "#A29BFE"), ("cogs", "تكلفة البضاعة", "#636E72"),
                        ("expenses", "المصروفات", "#FF2E63"), ("net_profit", "صافي الربح", "#00C896"),
                        ("items_sold", "القطع المباعة", "#FF8A00")):
            self.cards[k] = StatCard(t, c)
            row.addWidget(self.cards[k])
        lay.addLayout(row)
        self.debts_lbl = QLabel()
        self.debts_lbl.setStyleSheet("background:white;border-radius:12px;padding:10px 14px;font-weight:bold;")
        lay.addWidget(self.debts_lbl)
        tables = QHBoxLayout()
        for attr, title, heads in (("emp", "المبيعات حسب الموظف", ["الموظف", "الفواتير", "المبيعات"]),
                                   ("cat", "المصروفات حسب التصنيف", ["التصنيف", "المبلغ"]),
                                   ("low", "⚠️ تنبيهات المخزون", ["الموديل", "اللون", "المقاس", "الكمية"])):
            c = Card()
            v = QVBoxLayout(c)
            v.setContentsMargins(14, 14, 14, 14)
            v.addWidget(QLabel(f"<b>{title}</b>"))
            t = make_table(heads)
            setattr(self, attr, t)
            v.addWidget(t)
            tables.addWidget(c)
        lay.addLayout(tables, 1)

    @safe
    def refresh(self):
        r = services.period_report(_pydate(self.a.date()), _pydate(self.b.date()))
        for k, c in self.cards.items():
            c.set(str(r[k]) if k == "items_sold" else money(r[k]),
                  danger=(k == "net_profit" and r[k] < 0))
        debts = services.debts_summary()
        self.debts_lbl.setText(
            f"🟢 ليك عند العملاء (آجل): {money(debts['receivables'])}   "
            f"🔴 عليك للتجار (ديون): {money(debts['payables'])}"
        )
        fill(self.emp, [(n, v[0], money(v[1])) for n, v in r["by_emp"]])
        fill(self.cat, [(n, money(v)) for n, v in r["by_cat"]])
        fill(self.low, [(x["name"], x["color"], x["size"], x["qty"]) for x in services.low_stock()])

    @safe
    def copy_daily_whatsapp(self):
        QApplication.clipboard().setText(services.daily_whatsapp_report())
        info(self, "تم نسخ تقرير اليوم إلى الحافظة — جاهز للصق في واتساب")

    def open_debts(self):
        MerchantDebtsDialog(self.user, self).exec()
        self.refresh()


# ===================================================================== Employees
class EmployeesPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        lay = page_layout(self, "الموظفون والحسابات")
        bar = QHBoxLayout()
        for text, fn, kind in (("➕ إضافة موظف", self.add, "primary"), ("✏️ تعديل", self.edit, "flat2"),
                               ("حذف", self.delete, "danger")):
            b = btn(text, kind)
            bind(b, fn)
            bar.addWidget(b)
        bar.addStretch()
        lay.addLayout(bar)
        self.table = make_table(["الاسم", "اسم المستخدم", "كلمة المرور", "الصلاحية"])
        self.table.doubleClicked.connect(lambda *_: self.edit())
        lay.addWidget(self.table, 1)

    @safe
    def refresh(self):
        us = services.list_users()
        self.users = {u.id: u for u in us}
        fill(self.table, [(u.name, u.username, "••••••", ROLE_LABELS[u.role]) for u in us], [u.id for u in us])

    def add(self):
        if UserDialog(self.user, None, False, self).exec():
            self.refresh()

    def edit(self):
        uid = selected_id(self.table)
        if uid and UserDialog(self.user, self.users[uid], uid == self.user.id, self).exec():
            self.refresh()

    @safe
    def delete(self):
        uid = selected_id(self.table)
        if uid and ask(self, f"حذف حساب «{self.users[uid].name}»؟"):
            services.delete_user(self.user.id, uid)
            self.refresh()


# ===================================================================== Activity
class ActivityPage(QWidget):
    def __init__(self, user):
        super().__init__()
        lay = page_layout(self, "سجل النشاط")
        bar = QHBoxLayout()
        self.emp = QComboBox()
        self.emp.currentIndexChanged.connect(lambda *_: self.load())
        bar.addWidget(QLabel("الموظف:"))
        bar.addWidget(self.emp)
        bar.addStretch()
        lay.addLayout(bar)
        self.table = make_table(["التاريخ والوقت", "الموظف", "العملية"])
        lay.addWidget(self.table, 1)

    @safe
    def refresh(self):
        self.emp.blockSignals(True)
        cur = self.emp.currentData()
        self.emp.clear()
        self.emp.addItem("كل الموظفين", None)
        for u in services.list_users():
            self.emp.addItem(u.name, u.id)
        self.emp.setCurrentIndex(max(0, self.emp.findData(cur)))
        self.emp.blockSignals(False)
        self.load()

    @safe
    def load(self):
        fill(self.table, [(dtstr(a["date"]), a["user"], a["action"])
                          for a in services.list_activity(self.emp.currentData())])


# ===================================================================== Settings
class SettingsPage(QWidget):
    def __init__(self, user, on_logo, on_restored):
        super().__init__()
        self.user, self.on_logo, self.on_restored = user, on_logo, on_restored
        lay = page_layout(self, "الإعدادات والنسخ الاحتياطي")
        card = Card()
        v = QVBoxLayout(card)
        v.setContentsMargins(20, 20, 20, 20)
        v.setSpacing(12)
        for text, fn in (("🖼️ تغيير شعار المحل", self.logo),
                         ("🎬 اختيار فيديو شاشة البداية (5 ثوانٍ)", self.splash_video),
                         ("📊 تصدير كل البيانات إلى Excel", self.excel),
                         ("💾 نسخة احتياطية كاملة لقاعدة البيانات", self.backup),
                         ("♻️ استعادة نسخة احتياطية", self.restore)):
            b = btn(text, "flat2")
            b.setMinimumHeight(44)
            bind(b, fn)
            v.addWidget(b)
        v.addWidget(muted(f"مجلد النسخ التلقائية قبل الاستعادة: {BACKUPS}"))
        v.addWidget(muted(f"مجلد النسخ الاحتياطي التلقائي على الجهاز (عند الخروج/الإغلاق): {LOCAL_BACKUPS}"))
        lay.addWidget(card)

        wa_card = Card()
        wv = QVBoxLayout(wa_card)
        wv.setContentsMargins(20, 16, 20, 16)
        wv.setSpacing(10)
        wv.addWidget(QLabel("<b>📱 الإرسال التلقائي عبر واتساب (WhatsApp Cloud API)</b>"))
        wv.addWidget(muted("عند إدخال البيانات التالية يتم إرسال الفواتير ورسائل المتابعة تلقائياً بدون الضغط على Send:"))
        wrow = QHBoxLayout()
        self.wa_phone_id = QLineEdit()
        self.wa_phone_id.setPlaceholderText("Phone Number ID (من Meta)")
        self.wa_token = QLineEdit()
        self.wa_token.setEchoMode(QLineEdit.Password)
        self.wa_token.setPlaceholderText("Access Token (من Meta)")
        save_wa = btn("حفظ إعدادات واتساب")
        bind(save_wa, self.save_wa)
        wrow.addWidget(self.wa_phone_id, 1)
        wrow.addWidget(self.wa_token, 2)
        wrow.addWidget(save_wa)
        wv.addLayout(wrow)
        lay.addWidget(wa_card)
        lay.addStretch()

    @safe
    def refresh(self):
        self.wa_phone_id.setText(services.get_setting("wa_phone_id", "") or "")
        self.wa_token.setText(services.get_setting("wa_token", "") or "")

    @safe
    def save_wa(self):
        services.set_setting("wa_phone_id", self.wa_phone_id.text().strip())
        services.set_setting("wa_token", self.wa_token.text().strip())
        info(self, "تم حفظ إعدادات الواتساب التلقائي بنجاح")

    @safe
    def logo(self):
        p, _ = QFileDialog.getOpenFileName(self, "اختر الشعار", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if p:
            services.set_logo(p)
            self.on_logo()

    @safe
    def splash_video(self):
        p, _ = QFileDialog.getOpenFileName(self, "اختر فيديو شاشة البداية", "",
                                           "Videos (*.mp4 *.mov *.webm *.avi *.mkv)")
        if p:
            services.set_splash_video(p)
            info(self, "تم حفظ فيديو شاشة البداية بنجاح — سيظهر عند تشغيل البرنامج لمدة 5 ثوانٍ")

    @safe
    def excel(self):
        p, _ = QFileDialog.getSaveFileName(self, "حفظ ملف Excel", f"shouezy_{date.today()}.xlsx", "Excel (*.xlsx)")
        if p:
            services.export_excel(p)
            info(self, "تم تصدير البيانات بنجاح")

    @safe
    def backup(self):
        p, _ = QFileDialog.getSaveFileName(self, "حفظ النسخة الاحتياطية", f"shouezy_backup_{date.today()}.db",
                                           "Database (*.db)")
        if p:
            services.backup_db(p)
            info(self, "تم حفظ النسخة الاحتياطية بنجاح")

    @safe
    def restore(self):
        p, _ = QFileDialog.getOpenFileName(self, "اختر نسخة احتياطية", "", "Database (*.db)")
        if p and ask(self, "سيتم استبدال كل البيانات الحالية بالنسخة المختارة. هل تريد المتابعة؟"):
            services.restore_db(p)
            info(self, "تمت الاستعادة بنجاح. سيُغلق البرنامج الآن، افتحه مرة أخرى.")
            self.on_restored()

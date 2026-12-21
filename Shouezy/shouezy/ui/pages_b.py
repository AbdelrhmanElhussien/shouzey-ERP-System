"""Sales & Returns, Expenses, Reports, Employees, Activity, Settings — Modern Light Neon."""
import calendar
from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QDateEdit, QDoubleSpinBox, QFileDialog, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QSpinBox, QVBoxLayout, QWidget)

from .. import services
from ..config import BACKUPS, EXPENSE_CATS, LOCAL_BACKUPS, ROLE_ADMIN, ROLE_LABELS
from . import theme as T
from .dialogs import DailyDeductionDialog, InvoiceDialog, MerchantDebtsDialog, UserDialog
from .pages_a import page_layout
from .widgets import (BarChartWidget, Card, EmptyState, StatCard, StatusBadge, ask, ask_qty, bind, btn, dtstr, fill,
                      info, make_table, money, muted, safe, search_input, section_label, selected_id)


def _qdate(d):
    return QDate(d.year, d.month, d.day)


def _pydate(qd):
    return date(qd.year(), qd.month(), qd.day())


INV_HEADERS = ["رقم الفاتورة", "التاريخ", "البائع", "العميل", "الدفع", "الإجمالي", "المتبقي", "الحالة", ""]


def inv_rows(invs):
    return [(i["number"], dtstr(i["date"]), i["seller"], i["customer"], i["payment"], money(i["total"]),
             money(i.get("remaining", 0)), i["status"], "") for i in invs]


def _status_tone(status):
    if status == "مكتملة":
        return "success"
    if status == "مرتجع جزئي":
        return "warning"
    if status == "مرتجعة بالكامل":
        return "danger"
    return "info"


# =========================================================== Sales & Returns
class SalesPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user, self.iid = user, None
        lay = page_layout(self, "الفواتير والمرتجعات", "متابعة الفواتير وتنفيذ المرتجع الجزئي أو الكلي")

        filter_card = Card()
        bar = QHBoxLayout(filter_card)
        bar.setContentsMargins(16, 12, 16, 12)
        bar.setSpacing(10)
        self.search = search_input("رقم الفاتورة / اسم العميل / واتساب")
        self.period = QComboBox()
        for k, t in (("14days", "آخر 14 يوم"), ("today", "اليوم"), ("month", "هذا الشهر"), ("all", "كل الفترات")):
            self.period.addItem(t, k)
        self.emp = QComboBox()
        self.emp.addItem("كل الموظفين", None)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.period)
        if user.role == ROLE_ADMIN:
            bar.addWidget(self.emp)
        details = btn("عرض التفاصيل", "flat2", icon_name="eye")
        bind(details, self.show_details)
        bar.addWidget(details)
        lay.addWidget(filter_card)

        tcard = Card()
        tv = QVBoxLayout(tcard)
        tv.setContentsMargins(16, 14, 16, 14)
        tv.setSpacing(8)
        self.table = make_table(INV_HEADERS)
        self.table.doubleClicked.connect(lambda *_: self.show_details())
        self.table.itemSelectionChanged.connect(lambda: self.pick())
        self.inv_empty = EmptyState("لا توجد فواتير مطابقة للبحث حالياً", "receipt-text")
        tv.addWidget(self.table, 1)
        tv.addWidget(self.inv_empty)
        self.sum = muted("")
        tv.addWidget(self.sum)
        lay.addWidget(tcard, 2)

        icard = Card()
        iv = QVBoxLayout(icard)
        iv.setContentsMargins(16, 14, 16, 14)
        iv.setSpacing(10)
        ih = QHBoxLayout()
        ih.addWidget(section_label("أصناف الفاتورة المحددة (للمرتجع الجزئي أو الكلي)", "rotate-ccw", T.WARNING))
        ih.addStretch()
        self.whole = btn("إرجاع الفاتورة بالكامل", "danger", icon_name="rotate-ccw")
        bind(self.whole, self.return_all)
        ih.addWidget(self.whole)
        iv.addLayout(ih)
        self.items = make_table(["الموديل", "اللون", "المقاس", "المباع", "المرتجع", "المتاح", "السعر", ""])
        iv.addWidget(self.items, 1)
        lay.addWidget(icard, 1)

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
        self.table.setVisible(bool(invs))
        self.inv_empty.setVisible(not invs)
        for r, i in enumerate(invs):
            badge = StatusBadge(i["status"], _status_tone(i["status"]))
            self.table.setCellWidget(r, 7, badge)
            b = btn("مرتجع", "danger", icon_name="rotate-ccw", icon_size=14)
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
            b = btn("إرجاع", "flat2", icon_name="rotate-ccw", icon_size=14)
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
        lay = page_layout(self, "المصروفات", "تسجيل المصروفات وتذكير الإيجار والخصومات اليومية من الربح")

        # Register expense card
        card = Card()
        cv = QVBoxLayout(card)
        cv.setContentsMargins(16, 14, 16, 14)
        cv.setSpacing(10)
        cv.addWidget(section_label("تسجيل مصروف جديد", "wallet", T.DANGER))
        row = QHBoxLayout()
        row.setSpacing(10)
        self.cat = QComboBox()
        self.cat.addItems(EXPENSE_CATS)
        self.amount = QDoubleSpinBox()
        self.amount.setRange(0, 100_000_000)
        self.amount.setDecimals(2)
        self.amount.setPrefix("المبلغ: ")
        self.day = QDateEdit(QDate.currentDate())
        self.day.setCalendarPopup(True)
        self.note = QLineEdit()
        self.note.setPlaceholderText("ملاحظة (اختياري)")
        add = btn("تسجيل مصروف", "primary", icon_name="plus")
        bind(add, self.add)
        for w in (self.cat, self.amount, self.day):
            row.addWidget(w)
        row.addWidget(self.note, 1)
        row.addWidget(add)
        cv.addLayout(row)
        lay.addWidget(card)

        # Monthly rent reminder card
        rent_card = Card()
        rrow = QHBoxLayout(rent_card)
        rrow.setContentsMargins(16, 12, 16, 12)
        rrow.setSpacing(10)
        rrow.addWidget(section_label("تذكير الإيجار الشهري", "bell", T.WARNING))
        rrow.addWidget(QLabel("يوم الدفع"))
        self.rent_day = QSpinBox()
        self.rent_day.setRange(1, 31)
        self.rent_amt = QDoubleSpinBox()
        self.rent_amt.setRange(0, 100_000_000)
        self.rent_amt.setDecimals(2)
        save_rent = btn("حفظ المعاد", "flat2", icon_name="save")
        bind(save_rent, self.save_rent)
        rrow.addWidget(self.rent_day)
        rrow.addWidget(QLabel("المبلغ"))
        rrow.addWidget(self.rent_amt)
        rrow.addWidget(save_rent)
        rrow.addStretch()
        add_ded = btn("إضافة خصم يومي من الربح", "primary", icon_name="plus")
        bind(add_ded, self.add_daily_deduction)
        rrow.addWidget(add_ded)
        lay.addWidget(rent_card)

        # Filter bar
        fbar = QHBoxLayout()
        self.period = QComboBox()
        for k, t in (("month", "هذا الشهر"), ("3months", "آخر 3 شهور"), ("all", "كل الفترات")):
            self.period.addItem(t, k)
        self.period.currentIndexChanged.connect(lambda *_: self.load())
        purge = btn("مسح مصاريف أقدم من 3 شهور", "danger", icon_name="trash-2")
        bind(purge, self.purge)
        fbar.addWidget(QLabel("عرض الفترة:"))
        fbar.addWidget(self.period)
        fbar.addStretch()
        fbar.addWidget(purge)
        lay.addLayout(fbar)

        # Expense history card
        ecard = Card()
        ev = QVBoxLayout(ecard)
        ev.setContentsMargins(16, 14, 16, 14)
        ev.setSpacing(8)
        ev.addWidget(section_label("سجل المصروفات", "receipt-text", T.DANGER))
        self.table = make_table(["التصنيف", "المبلغ", "التاريخ", "ملاحظة", "سجّله"])
        self.exp_empty = EmptyState("لا توجد مصروفات مسجلة في هذه الفترة", "wallet")
        ev.addWidget(self.table, 1)
        ev.addWidget(self.exp_empty)
        foot = QHBoxLayout()
        self.total = QLabel()
        self.total.setStyleSheet(f"font-weight:bold;font-size:15px;color:{T.TEXT_PRIMARY};")
        rm = btn("حذف المحدد", "danger", icon_name="trash-2")
        bind(rm, self.delete)
        foot.addWidget(self.total, 1)
        foot.addWidget(rm)
        ev.addLayout(foot)
        lay.addWidget(ecard, 1)

        # Daily profit deductions card
        dcard = Card()
        dv = QVBoxLayout(dcard)
        dv.setContentsMargins(16, 14, 16, 14)
        dv.setSpacing(8)
        dv.addWidget(section_label("سجل الخصومات اليومية من الربح (إيجار / كهرباء / جمعية ...)", "chart-line", T.ELECTRIC_PURPLE))
        self.ded_table = make_table(["التاريخ", "المبلغ المخصوم", "الغرض", "ملاحظة", "المدير"])
        self.ded_empty = EmptyState("لا توجد خصومات يومية مسجلة في هذه الفترة", "inbox")
        dv.addWidget(self.ded_table, 1)
        dv.addWidget(self.ded_empty)
        dfoot = QHBoxLayout()
        self.ded_total = QLabel()
        self.ded_total.setStyleSheet(f"font-weight:bold;font-size:15px;color:{T.ELECTRIC_PURPLE};")
        drm = btn("حذف الخصم المحدد", "danger", icon_name="trash-2")
        bind(drm, self.delete_deduction)
        dfoot.addWidget(self.ded_total, 1)
        dfoot.addWidget(drm)
        dv.addLayout(dfoot)
        lay.addWidget(dcard, 1)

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
        self.table.setVisible(bool(ex))
        self.exp_empty.setVisible(not ex)
        self.total.setText(f"إجمالي المصروفات: {money(sum(e['amount'] for e in ex))}")

        deds = services.list_daily_deductions(start=start, end=today if start else None)
        fill(self.ded_table, [(d["date"].strftime("%Y-%m-%d"), money(d["amount"]), d["purpose"], d["note"], d["user"])
                              for d in deds], [d["id"] for d in deds])
        self.ded_table.setVisible(bool(deds))
        self.ded_empty.setVisible(not deds)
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
        lay = page_layout(self, "التقارير والأرباح", "تحليل المبيعات والأرباح والمصروفات والديون")

        ctrl = Card()
        bar = QHBoxLayout(ctrl)
        bar.setContentsMargins(16, 12, 16, 12)
        bar.setSpacing(10)
        today = date.today()
        self.a = QDateEdit(_qdate(today.replace(day=1)))
        self.b = QDateEdit(_qdate(today))
        for d in (self.a, self.b):
            d.setCalendarPopup(True)
        go = btn("عرض التقرير", "primary", icon_name="refresh-cw")
        bind(go, self.refresh)
        wa_copy = btn("نسخ تقرير النهاردة للواتساب", "flat2", icon_name="copy")
        bind(wa_copy, self.copy_daily_whatsapp)
        debts_btn = btn("ديون التجار", "flat2", icon_name="hand-coins")
        bind(debts_btn, self.open_debts)
        for w in (QLabel("من"), self.a, QLabel("إلى"), self.b, go):
            bar.addWidget(w)
        bar.addStretch()
        bar.addWidget(debts_btn)
        bar.addWidget(wa_copy)
        lay.addWidget(ctrl)

        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(12)
        self.cards = {}
        specs = [
            ("sales", "إجمالي المبيعات", T.PRIMARY_BLUE, "trending-up"),
            ("net_sales", "صافي المبيعات", T.INFO, "chart-line"),
            ("shipping", "الشحن", T.ELECTRIC_PURPLE, "truck"),
            ("cogs", "تكلفة البضاعة", T.WARNING, "wallet"),
            ("expenses", "المصروفات", T.DANGER, "wallet"),
            ("net_profit", "صافي الربح", T.SUCCESS, "chart-pie"),
            ("items_sold", "القطع المباعة", T.AMBER_GLOW, "package"),
        ]
        for i, (k, t, c, ic) in enumerate(specs):
            self.cards[k] = StatCard(t, c, ic)
            kpi_grid.addWidget(self.cards[k], i // 4, i % 4)
        lay.addLayout(kpi_grid)

        dcard = Card()
        dl = QHBoxLayout(dcard)
        dl.setContentsMargins(18, 12, 18, 12)
        self.rec_lbl = QLabel()
        self.rec_lbl.setStyleSheet(f"color:{T.INFO_DARK};font-weight:bold;font-size:14px;border:none;background:transparent;")
        self.pay_lbl = QLabel()
        self.pay_lbl.setStyleSheet(f"color:{T.DANGER_DARK};font-weight:bold;font-size:14px;border:none;background:transparent;")
        dl.addWidget(self.rec_lbl)
        dl.addSpacing(24)
        dl.addWidget(self.pay_lbl)
        dl.addStretch()
        lay.addWidget(dcard)

        # Charts row (real data only)
        charts_row = QHBoxLayout()
        charts_row.setSpacing(14)
        ec_card = Card()
        ecv = QVBoxLayout(ec_card)
        ecv.setContentsMargins(16, 12, 16, 12)
        ecv.addWidget(section_label("رسم بياني: المبيعات حسب الموظف", "chart-line", T.PRIMARY_BLUE))
        self.emp_chart = BarChartWidget(T.NEON_BLUE, T.ELECTRIC_PURPLE)
        ecv.addWidget(self.emp_chart)
        charts_row.addWidget(ec_card)

        cc_card = Card()
        ccv = QVBoxLayout(cc_card)
        ccv.setContentsMargins(16, 12, 16, 12)
        ccv.addWidget(section_label("رسم بياني: المصروفات حسب التصنيف", "chart-pie", T.DANGER))
        self.cat_chart = BarChartWidget(T.NEON_PINK, T.DANGER)
        ccv.addWidget(self.cat_chart)
        charts_row.addWidget(cc_card)
        lay.addLayout(charts_row)

        tables = QHBoxLayout()
        tables.setSpacing(14)
        for attr, title, ic_name, col, heads in (
            ("emp", "المبيعات حسب الموظف", "users", T.PRIMARY_BLUE, ["الموظف", "الفواتير", "المبيعات"]),
            ("cat", "المصروفات حسب التصنيف", "wallet", T.DANGER, ["التصنيف", "المبلغ"]),
            ("low", "تنبيهات المخزون", "triangle-alert", T.WARNING, ["الموديل", "اللون", "المقاس", "الكمية"]),
        ):
            c = Card()
            v = QVBoxLayout(c)
            v.setContentsMargins(14, 14, 14, 14)
            v.addWidget(section_label(title, ic_name, col))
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
        self.rec_lbl.setText(f"ليك عند العملاء (آجل): {money(debts['receivables'])}")
        self.pay_lbl.setText(f"عليك للتجار (ديون): {money(debts['payables'])}")
        self.emp_chart.set_data([(n, v[1], money(v[1])) for n, v in r["by_emp"]])
        self.cat_chart.set_data([(n, v, money(v)) for n, v in r["by_cat"]])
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
        lay = page_layout(self, "الموظفون والحسابات", "إدارة صلاحيات وحسابات المستخدمين")
        bar = QHBoxLayout()
        bar.setSpacing(10)
        for text, ic, fn, kind in (
            ("إضافة موظف", "plus", self.add, "primary"),
            ("تعديل", "pencil", self.edit, "flat2"),
            ("حذف", "trash-2", self.delete, "danger"),
        ):
            b = btn(text, kind, icon_name=ic)
            bind(b, fn)
            bar.addWidget(b)
        bar.addStretch()
        lay.addLayout(bar)
        tcard = Card()
        tv = QVBoxLayout(tcard)
        tv.setContentsMargins(16, 14, 16, 14)
        self.table = make_table(["الاسم", "اسم المستخدم", "كلمة المرور", "الصلاحية"])
        self.table.doubleClicked.connect(lambda *_: self.edit())
        tv.addWidget(self.table, 1)
        lay.addWidget(tcard, 1)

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
        lay = page_layout(self, "سجل النشاط", "مراقبة جميع العمليات والتعديلات داخل النظام")
        ctrl = Card()
        bar = QHBoxLayout(ctrl)
        bar.setContentsMargins(16, 12, 16, 12)
        self.emp = QComboBox()
        self.emp.currentIndexChanged.connect(lambda *_: self.load())
        bar.addWidget(QLabel("تصفية حسب الموظف:"))
        bar.addWidget(self.emp)
        bar.addStretch()
        lay.addWidget(ctrl)

        tcard = Card()
        tv = QVBoxLayout(tcard)
        tv.setContentsMargins(16, 14, 16, 14)
        self.table = make_table(["التاريخ والوقت", "الموظف", "العملية"])
        self.act_empty = EmptyState("لا توجد حركات مسجلة حالياً", "activity")
        tv.addWidget(self.table, 1)
        tv.addWidget(self.act_empty)
        lay.addWidget(tcard, 1)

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
        rows = [(dtstr(a["date"]), a["user"], a["action"]) for a in services.list_activity(self.emp.currentData())]
        fill(self.table, rows)
        self.table.setVisible(bool(rows))
        self.act_empty.setVisible(not rows)


# ===================================================================== Settings
class SettingsPage(QWidget):
    def __init__(self, user, on_logo, on_restored):
        super().__init__()
        self.user, self.on_logo, self.on_restored = user, on_logo, on_restored
        lay = page_layout(self, "الإعدادات والنسخ الاحتياطي", "تخصيص الشعار وفيديو البداية والنسخ الاحتياطي وواتساب API")

        card = Card()
        v = QVBoxLayout(card)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(12)
        v.addWidget(section_label("العلامة التجارية والنسخ الاحتياطي", "database", T.PRIMARY_BLUE))
        for text, ic, fn in (
            ("تغيير شعار المحل", "image", self.logo),
            ("اختيار فيديو شاشة البداية (5 ثوانٍ)", "video", self.splash_video),
            ("تصدير كل البيانات إلى Excel", "file-spreadsheet", self.excel),
            ("نسخة احتياطية كاملة لقاعدة البيانات", "download", self.backup),
            ("استعادة نسخة احتياطية", "upload", self.restore),
        ):
            b = btn(text, "flat2", icon_name=ic)
            b.setMinimumHeight(44)
            bind(b, fn)
            v.addWidget(b)
        v.addWidget(muted(f"مجلد النسخ التلقائية قبل الاستعادة: {BACKUPS}"))
        v.addWidget(muted(f"مجلد النسخ الاحتياطي التلقائي على الجهاز (عند الخروج/الإغلاق): {LOCAL_BACKUPS}"))
        lay.addWidget(card)

        wa_card = Card()
        wv = QVBoxLayout(wa_card)
        wv.setContentsMargins(20, 18, 20, 18)
        wv.setSpacing(10)
        wv.addWidget(section_label("الإرسال التلقائي عبر واتساب (WhatsApp Cloud API)", "message-circle", T.SUCCESS))
        wv.addWidget(muted("عند إدخال البيانات التالية يتم إرسال الفواتير ورسائل المتابعة تلقائياً بدون الضغط على Send:"))
        wrow = QHBoxLayout()
        wrow.setSpacing(10)
        self.wa_phone_id = QLineEdit()
        self.wa_phone_id.setPlaceholderText("Phone Number ID (من Meta)")
        self.wa_token = QLineEdit()
        self.wa_token.setEchoMode(QLineEdit.Password)
        self.wa_token.setPlaceholderText("Access Token (من Meta)")
        save_wa = btn("حفظ إعدادات واتساب", "primary", icon_name="save")
        bind(save_wa, self.save_wa)
        wrow.addWidget(self.wa_phone_id, 1)
        wrow.addWidget(self.wa_token, 2)
        wrow.addWidget(save_wa)
        wv.addLayout(wrow)
        lay.addWidget(wa_card)

        gd_card = Card()
        gv = QVBoxLayout(gd_card)
        gv.setContentsMargins(20, 18, 20, 18)
        gv.setSpacing(10)
        gv.addWidget(section_label("النسخ الاحتياطي التلقائي على Google Drive", "upload", T.PRIMARY_BLUE))
        self.gd_status = muted("")
        gv.addWidget(self.gd_status)
        grow = QHBoxLayout()
        grow.setSpacing(10)
        gd_dir_btn = btn("اختيار مجلد Google Drive للمزامنة", "flat2", icon_name="database")
        gd_cred_btn = btn("ربط Google Drive API (credentials.json)", "flat2", icon_name="lock")
        gd_now_btn = btn("رفع نسخة الآن", "primary", icon_name="upload")
        bind(gd_dir_btn, self.pick_gdrive_dir)
        bind(gd_cred_btn, self.pick_gdrive_creds)
        bind(gd_now_btn, self.backup_gdrive_now)
        grow.addWidget(gd_dir_btn)
        grow.addWidget(gd_cred_btn)
        grow.addWidget(gd_now_btn)
        grow.addStretch()
        gv.addLayout(grow)
        lay.addWidget(gd_card)
        lay.addStretch()

    @safe
    def refresh(self):
        self.wa_phone_id.setText(services.get_setting("wa_phone_id", "") or "")
        self.wa_token.setText(services.get_setting("wa_token", "") or "")
        email = services.get_setting("gdrive_email", services.DEFAULT_GDRIVE_EMAIL) or services.DEFAULT_GDRIVE_EMAIL
        gdir = services.get_gdrive_sync_dir()
        has_api = services.GDRIVE_CREDS_PATH.exists()
        if has_api:
            self.gd_status.setText(f"الحساب: {email} — متصل عبر Google Drive API (يرفع تلقائياً عند الخروج/الإغلاق).")
        elif gdir:
            self.gd_status.setText(f"الحساب: {email} — مجلد المزامنة: {gdir} (يرفع تلقائياً عند الخروج/الإغلاق).")
        else:
            self.gd_status.setText(
                f"الحساب المستهدف: {email} — اختر مجلد Google Drive for Desktop أو اربط credentials.json للتفعيل التلقائي."
            )

    @safe
    def pick_gdrive_dir(self):
        d = QFileDialog.getExistingDirectory(self, "اختر مجلد Google Drive للمزامنة")
        if d:
            services.set_setting("gdrive_dir", d)
            services.set_setting("gdrive_email", services.DEFAULT_GDRIVE_EMAIL)
            self.refresh()
            info(self, "تم حفظ مجلد Google Drive — سيتم رفع النسخة الاحتياطية إليه تلقائياً عند الخروج أو إغلاق البرنامج")

    @safe
    def pick_gdrive_creds(self):
        p, _ = QFileDialog.getOpenFileName(self, "اختر ملف credentials.json", "", "JSON (*.json)")
        if p:
            services.set_gdrive_credentials(p)
            self.refresh()
            info(self, "تم حفظ credentials.json — سيتم ربط الحساب ورفع النسخ تلقائياً عند الخروج/الإغلاق")

    @safe
    def backup_gdrive_now(self):
        dst = services.BACKUPS / f"manual_{date.today()}.db"
        services.backup_db(dst)
        res = services.upload_backup_to_gdrive(dst)
        if res == "api":
            info(self, "تم رفع النسخة الاحتياطية إلى Google Drive بنجاح!")
        elif res:
            info(self, f"تم حفظ النسخة داخل مجلد Google Drive للمزامنة:\n{res}")
        else:
            info(self, "لم يتم ربط Google Drive بعد — اختر مجلد المزامنة أو أضف credentials.json أولاً.", "تنبيه")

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

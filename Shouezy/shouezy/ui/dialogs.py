"""Dialogs: products, stock grid, users, password, invoice details."""
from datetime import date
from urllib.parse import quote

from PySide6.QtCore import QDate, Qt, QUrl
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDateEdit, QDialog, QDoubleSpinBox, QFileDialog,
                               QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QSpinBox, QTableWidget,
                               QVBoxLayout)
from PySide6.QtGui import QDesktopServices, QPixmap

from .. import services
from ..config import COLORS, ROLE_ADMIN, ROLE_EMP, ROLE_LABELS, SIZES
from ..services import ServiceError
from .widgets import (ask, btn, bind, button_row, dtstr, fill, info, make_table, money, muted, open_whatsapp,
                      pixmap_for, safe, selected_id, warn)


class StockGrid(QTableWidget):
    """Colors (rows) x sizes (columns) quantity entry grid."""

    def __init__(self):
        super().__init__(len(COLORS), len(SIZES))
        self.setHorizontalHeaderLabels([str(s) for s in SIZES])
        self.setVerticalHeaderLabels(COLORS)
        self.spins = {}
        for r, color in enumerate(COLORS):
            for c, size in enumerate(SIZES):
                sp = QSpinBox()
                sp.setRange(0, 9999)
                sp.setButtonSymbols(QSpinBox.NoButtons)
                sp.setAlignment(Qt.AlignCenter)
                self.setCellWidget(r, c, sp)
                self.spins[(color, size)] = sp
            self.setRowHeight(r, 40)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.setMinimumHeight(420)

    def values(self):
        return {k: s.value() for k, s in self.spins.items() if s.value() > 0}


class ProductDialog(QDialog):
    def __init__(self, user, product=None, parent=None):
        super().__init__(parent)
        self.user, self.product, self.image = user, product, None
        admin = user.role == ROLE_ADMIN
        self.setWindowTitle("تعديل الموديل" if product else "إضافة موديل جديد")
        self.setMinimumWidth(720 if not product else 420)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.name = QLineEdit(product.name if product else "")
        self.buy, self.sell = QDoubleSpinBox(), QDoubleSpinBox()
        for sp in (self.buy, self.sell):
            sp.setRange(0, 10_000_000)
            sp.setDecimals(2)
        if product:
            self.buy.setValue(product.purchase_price)
            self.sell.setValue(product.selling_price)
        form.addRow("اسم الموديل", self.name)
        if admin:
            form.addRow("سعر الشراء", self.buy)
        form.addRow("سعر البيع", self.sell)
        lay.addLayout(form)
        row = QHBoxLayout()
        self.preview = QLabel()
        self.preview.setPixmap(pixmap_for(product.image if product else None, 110))
        pick = btn("اختيار صورة", "flat2")
        bind(pick, self.pick)
        row.addWidget(self.preview)
        row.addWidget(pick)
        row.addStretch()
        lay.addLayout(row)
        self.grid = None
        if not product:
            lay.addWidget(muted("الكميات المتاحة لكل لون ومقاس (اتركها 0 للألوان غير المتوفرة)"))
            self.grid = StockGrid()
            lay.addWidget(self.grid)
        lay.addLayout(button_row(self))

    def pick(self):
        path, _ = QFileDialog.getOpenFileName(self, "اختر صورة المنتج", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if path:
            self.image = path
            self.preview.setPixmap(QPixmap(path).scaled(110, 110, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def accept(self):
        try:
            if self.product:
                buy = self.buy.value() if self.user.role == ROLE_ADMIN else None
                services.update_product(self.user.id, self.product.id, self.name.text(), buy,
                                        self.sell.value(), self.image)
            else:
                services.create_product(self.user.id, self.name.text(), self.buy.value(), self.sell.value(),
                                        self.image, self.grid.values())
        except ServiceError as e:
            warn(self, str(e))
            return
        super().accept()


class FollowUpDialog(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("💬 متابعة رضا العملاء (بعد 12 ساعة من استلام الفاتورة)")
        self.setMinimumSize(780, 460)
        lay = QVBoxLayout(self)
        lay.addWidget(muted("العملاء الذين مرّ 12 ساعة أو أكثر على استلامهم الفاتورة عبر واتساب:"))
        self.table = make_table(["رقم الفاتورة", "العميل", "واتساب", "إرسال الفاتورة", "إرسال المتابعة", "تخطي"])
        lay.addWidget(self.table, 1)
        close_btn = btn("إغلاق", "flat2")
        close_btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close_btn)
        lay.addLayout(row)
        self.load()

    @safe
    def load(self):
        rows = services.due_followups(12)
        fill(self.table, [
            (r["number"], r["customer"], r["whatsapp"], dtstr(r["wa_sent_at"]), "", "")
            for r in rows
        ], [r["id"] for r in rows])
        for idx, r in enumerate(rows):
            sb = btn("📱 إرسال متابعة")
            sb.clicked.connect(lambda *_, inv=r: self.send_one(inv))
            self.table.setCellWidget(idx, 4, sb)
            sk = btn("تخطي", "flat2")
            sk.clicked.connect(lambda *_, iid=r["id"]: self.skip_one(iid))
            self.table.setCellWidget(idx, 5, sk)

    @safe
    def send_one(self, inv):
        open_whatsapp(inv["whatsapp"], services.followup_whatsapp_message(inv))
        services.mark_followup_sent(self.user.id, inv["id"])
        self.load()

    @safe
    def skip_one(self, iid):
        services.mark_followup_sent(self.user.id, iid)
        self.load()


class StockDialog(QDialog):
    """Add colors / sizes (quantities are ADDED to the existing stock)."""

    def __init__(self, user, product, parent=None):
        super().__init__(parent)
        self.user, self.product = user, product
        self.setWindowTitle(f"إضافة ألوان / مقاسات - {product.name}")
        self.setMinimumWidth(720)
        lay = QVBoxLayout(self)
        lay.addWidget(muted("أدخل الكميات المراد إضافتها (تُضاف إلى الكميات الحالية)"))
        self.grid = StockGrid()
        lay.addWidget(self.grid)
        lay.addLayout(button_row(self))

    def accept(self):
        try:
            vals = self.grid.values()
            if not vals:
                raise ServiceError("أدخل كمية واحدة على الأقل")
            services.add_stock(self.user.id, self.product.id, vals)
        except ServiceError as e:
            warn(self, str(e))
            return
        super().accept()


class FollowUpDialog(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("💬 متابعة رضا العملاء (بعد 12 ساعة من استلام الفاتورة)")
        self.setMinimumSize(780, 460)
        lay = QVBoxLayout(self)
        lay.addWidget(muted("العملاء الذين مرّ 12 ساعة أو أكثر على استلامهم الفاتورة عبر واتساب:"))
        self.table = make_table(["رقم الفاتورة", "العميل", "واتساب", "إرسال الفاتورة", "إرسال المتابعة", "تخطي"])
        lay.addWidget(self.table, 1)
        close_btn = btn("إغلاق", "flat2")
        close_btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close_btn)
        lay.addLayout(row)
        self.load()

    @safe
    def load(self):
        rows = services.due_followups(12)
        fill(self.table, [
            (r["number"], r["customer"], r["whatsapp"], dtstr(r["wa_sent_at"]), "", "")
            for r in rows
        ], [r["id"] for r in rows])
        for idx, r in enumerate(rows):
            sb = btn("📱 إرسال متابعة")
            sb.clicked.connect(lambda *_, inv=r: self.send_one(inv))
            self.table.setCellWidget(idx, 4, sb)
            sk = btn("تخطي", "flat2")
            sk.clicked.connect(lambda *_, iid=r["id"]: self.skip_one(iid))
            self.table.setCellWidget(idx, 5, sk)

    @safe
    def send_one(self, inv):
        open_whatsapp(inv["whatsapp"], services.followup_whatsapp_message(inv))
        services.mark_followup_sent(self.user.id, inv["id"])
        self.load()

    @safe
    def skip_one(self, iid):
        services.mark_followup_sent(self.user.id, iid)
        self.load()


class UserDialog(QDialog):
    def __init__(self, actor, user=None, self_edit=False, parent=None):
        super().__init__(parent)
        self.actor, self.user = actor, user
        self.setWindowTitle("تعديل حسابي" if self_edit else ("تعديل حساب" if user else "إضافة موظف"))
        self.setMinimumWidth(400)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.name = QLineEdit(user.name if user else "")
        self.username = QLineEdit(user.username if user else "")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("اتركه فارغاً للإبقاء على كلمة المرور الحالية" if user else "كلمة المرور")
        self.role = QComboBox()
        for k in (ROLE_EMP, ROLE_ADMIN):
            self.role.addItem(ROLE_LABELS[k], k)
        if user:
            self.role.setCurrentIndex(self.role.findData(user.role))
        self.role.setEnabled(not self_edit)
        form.addRow("الاسم", self.name)
        form.addRow("اسم المستخدم", self.username)
        form.addRow("كلمة المرور", self.password)
        form.addRow("الصلاحية", self.role)
        lay.addLayout(form)
        lay.addLayout(button_row(self))

    def accept(self):
        try:
            self.result_user = services.save_user(self.actor.id, self.user.id if self.user else None,
                                                  self.name.text(), self.username.text(), self.password.text(),
                                                  self.role.currentData())
        except ServiceError as e:
            warn(self, str(e))
            return
        super().accept()


class FollowUpDialog(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("💬 متابعة رضا العملاء (بعد 12 ساعة من استلام الفاتورة)")
        self.setMinimumSize(780, 460)
        lay = QVBoxLayout(self)
        lay.addWidget(muted("العملاء الذين مرّ 12 ساعة أو أكثر على استلامهم الفاتورة عبر واتساب:"))
        self.table = make_table(["رقم الفاتورة", "العميل", "واتساب", "إرسال الفاتورة", "إرسال المتابعة", "تخطي"])
        lay.addWidget(self.table, 1)
        close_btn = btn("إغلاق", "flat2")
        close_btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close_btn)
        lay.addLayout(row)
        self.load()

    @safe
    def load(self):
        rows = services.due_followups(12)
        fill(self.table, [
            (r["number"], r["customer"], r["whatsapp"], dtstr(r["wa_sent_at"]), "", "")
            for r in rows
        ], [r["id"] for r in rows])
        for idx, r in enumerate(rows):
            sb = btn("📱 إرسال متابعة")
            sb.clicked.connect(lambda *_, inv=r: self.send_one(inv))
            self.table.setCellWidget(idx, 4, sb)
            sk = btn("تخطي", "flat2")
            sk.clicked.connect(lambda *_, iid=r["id"]: self.skip_one(iid))
            self.table.setCellWidget(idx, 5, sk)

    @safe
    def send_one(self, inv):
        open_whatsapp(inv["whatsapp"], services.followup_whatsapp_message(inv))
        services.mark_followup_sent(self.user.id, inv["id"])
        self.load()

    @safe
    def skip_one(self, iid):
        services.mark_followup_sent(self.user.id, iid)
        self.load()


class ChangePasswordDialog(QDialog):
    def __init__(self, uid, forced=False, parent=None):
        super().__init__(parent)
        self.uid = uid
        self.setWindowTitle("تغيير كلمة المرور")
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        if forced:
            lay.addWidget(muted("لأسباب أمنية يجب تغيير كلمة المرور الافتراضية قبل المتابعة."))
        form = QFormLayout()
        self.p1, self.p2 = QLineEdit(), QLineEdit()
        for e in (self.p1, self.p2):
            e.setEchoMode(QLineEdit.Password)
        form.addRow("كلمة المرور الجديدة", self.p1)
        form.addRow("تأكيد كلمة المرور", self.p2)
        lay.addLayout(form)
        lay.addLayout(button_row(self, "تغيير"))

    def accept(self):
        try:
            services.change_password(self.uid, self.p1.text(), self.p2.text())
        except ServiceError as e:
            warn(self, str(e))
            return
        super().accept()


class FollowUpDialog(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("💬 متابعة رضا العملاء (بعد 12 ساعة من استلام الفاتورة)")
        self.setMinimumSize(780, 460)
        lay = QVBoxLayout(self)
        lay.addWidget(muted("العملاء الذين مرّ 12 ساعة أو أكثر على استلامهم الفاتورة عبر واتساب:"))
        self.table = make_table(["رقم الفاتورة", "العميل", "واتساب", "إرسال الفاتورة", "إرسال المتابعة", "تخطي"])
        lay.addWidget(self.table, 1)
        close_btn = btn("إغلاق", "flat2")
        close_btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close_btn)
        lay.addLayout(row)
        self.load()

    @safe
    def load(self):
        rows = services.due_followups(12)
        fill(self.table, [
            (r["number"], r["customer"], r["whatsapp"], dtstr(r["wa_sent_at"]), "", "")
            for r in rows
        ], [r["id"] for r in rows])
        for idx, r in enumerate(rows):
            sb = btn("📱 إرسال متابعة")
            sb.clicked.connect(lambda *_, inv=r: self.send_one(inv))
            self.table.setCellWidget(idx, 4, sb)
            sk = btn("تخطي", "flat2")
            sk.clicked.connect(lambda *_, iid=r["id"]: self.skip_one(iid))
            self.table.setCellWidget(idx, 5, sk)

    @safe
    def send_one(self, inv):
        open_whatsapp(inv["whatsapp"], services.followup_whatsapp_message(inv))
        services.mark_followup_sent(self.user.id, inv["id"])
        self.load()

    @safe
    def skip_one(self, iid):
        services.mark_followup_sent(self.user.id, iid)
        self.load()


class InvoiceDialog(QDialog):
    def __init__(self, inv, parent=None):
        super().__init__(parent)
        self.inv = inv
        self.setWindowTitle(f"فاتورة {inv['number']}")
        self.setMinimumSize(640, 520)
        lay = QVBoxLayout(self)
        head = QLabel(f"<b>{inv['number']}</b> — {dtstr(inv['date'])}<br>"
                      f"البائع: {inv['seller']} &nbsp;|&nbsp; العميل: {inv['customer']}"
                      f"{' (' + inv['whatsapp'] + ')' if inv['whatsapp'] else ''}<br>"
                      f"طريقة الدفع: {inv['payment']} &nbsp;|&nbsp; الحالة: {inv['status']}")
        lay.addWidget(head)
        t = make_table(["الموديل", "اللون", "المقاس", "الكمية", "المرتجع", "السعر", "الإجمالي"])
        fill(t, [(x["name"], x["color"], x["size"], x["qty"], x["returned"], money(x["price"]),
                  money(x["price"] * x["qty"])) for x in inv["items"]])
        lay.addWidget(t)
        lay.addWidget(QLabel(f"الإجمالي الفرعي: {money(inv['subtotal'])} &nbsp;|&nbsp; الخصم: {money(inv['discount'])}"
                             f" &nbsp;|&nbsp; الشحن: {money(inv['shipping'])}"))
        if inv.get("remaining", 0) > 0 or inv["payment"] == "آجل / جزء منه":
            lay.addWidget(QLabel(f"المدفوع: {money(inv.get('paid', 0))} &nbsp;|&nbsp; "
                                 f"<b style='color:#D6254F;'>المتبقي: {money(inv.get('remaining', 0))}</b>"))
        tot = QLabel(f"الإجمالي النهائي: {money(inv['total'])}")
        tot.setStyleSheet("font-size:18px;font-weight:bold;color:#FF2E63;")
        lay.addWidget(tot)
        foot = QHBoxLayout()
        wa_btn = btn("📱 إرسال الفاتورة واتساب", "flat2")
        bind(wa_btn, self.send_whatsapp)
        fu_btn = btn("💬 متابعة رضا العميل", "flat2")
        bind(fu_btn, self.send_followup)
        close_btn = btn("إغلاق")
        close_btn.clicked.connect(self.accept)
        foot.addWidget(wa_btn)
        foot.addWidget(fu_btn)
        foot.addStretch()
        foot.addWidget(close_btn)
        lay.addLayout(foot)

    def send_whatsapp(self):
        phone = (self.inv.get("whatsapp") or "").strip()
        if not phone:
            warn(self, "لا يوجد رقم واتساب مسجل لهذه الفاتورة")
            return
        lines = [
            "مرحباً بك في *Shouezy* 👠",
            f"فاتورة رقم: *{self.inv['number']}*",
            f"التاريخ: {dtstr(self.inv['date'])}",
            f"العميل: {self.inv['customer']}",
            "",
            "*الأصناف:*",
        ]
        for x in self.inv["items"]:
            lines.append(f"- {x['name']} ({x['color']} - مقاس {x['size']}) × {x['qty']} = {money(x['price'] * x['qty'])}")
        lines.append("")
        if self.inv["discount"] > 0:
            lines.append(f"الخصم: {money(self.inv['discount'])}")
        if self.inv["shipping"] > 0:
            lines.append(f"الشحن: {money(self.inv['shipping'])}")
        lines.append(f"*الإجمالي النهائي: {money(self.inv['total'])}*")
        if self.inv.get("remaining", 0) > 0:
            lines.append(f"المدفوع: {money(self.inv.get('paid', 0))}")
            lines.append(f"المتبقي: {money(self.inv.get('remaining', 0))}")
        lines.append(f"طريقة الدفع: {self.inv['payment']}")
        lines.append("شكراً لتعاملكم معنا!")
        services.mark_invoice_whatsapp_sent(self.inv["id"])
        open_whatsapp(phone, "\n".join(lines))

    def send_followup(self):
        phone = (self.inv.get("whatsapp") or "").strip()
        if not phone:
            warn(self, "لا يوجد رقم واتساب مسجل لهذه الفاتورة")
            return
        open_whatsapp(phone, services.followup_whatsapp_message(self.inv))


class MerchantDebtsDialog(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("📒 ديون التجار")
        self.setMinimumSize(780, 540)
        lay = QVBoxLayout(self)
        form = QHBoxLayout()
        self.mname = QLineEdit()
        self.mname.setPlaceholderText("اسم التاجر")
        self.mtotal = QDoubleSpinBox()
        self.mtotal.setRange(0, 100_000_000)
        self.mtotal.setPrefix("إجمالي: ")
        self.mpaid = QDoubleSpinBox()
        self.mpaid.setRange(0, 100_000_000)
        self.mpaid.setPrefix("مدفوع: ")
        self.mday = QDateEdit(QDate.currentDate())
        self.mday.setCalendarPopup(True)
        self.mnote = QLineEdit()
        self.mnote.setPlaceholderText("ملاحظة")
        add_btn = btn("➕ إضافة دين")
        bind(add_btn, self.add)
        for w in (self.mname, self.mtotal, self.mpaid, self.mday, self.mnote, add_btn):
            form.addWidget(w)
        lay.addLayout(form)
        self.table = make_table(["التاجر", "الإجمالي", "المدفوع", "المتبقي", "التاريخ", "ملاحظة", ""])
        lay.addWidget(self.table, 1)
        foot = QHBoxLayout()
        self.tot_lbl = QLabel()
        self.tot_lbl.setStyleSheet("font-weight:bold;color:#D6254F;")
        del_btn = btn("حذف المحدد", "danger")
        bind(del_btn, self.delete)
        close_btn = btn("إغلاق", "flat2")
        close_btn.clicked.connect(self.accept)
        foot.addWidget(self.tot_lbl, 1)
        foot.addWidget(del_btn)
        foot.addWidget(close_btn)
        lay.addLayout(foot)
        self.load()

    @safe
    def load(self):
        rows = services.list_merchant_debts()
        fill(self.table, [(d["merchant"], money(d["total"]), money(d["paid"]), money(d["remaining"]),
                           d["date"].strftime("%Y-%m-%d"), d["note"], "") for d in rows], [d["id"] for d in rows])
        for r, d in enumerate(rows):
            b = btn("سداد", "flat2")
            b.setEnabled(d["remaining"] > 0)
            b.clicked.connect(lambda *_, row=d: self.pay(row))
            self.table.setCellWidget(r, 6, b)
        self.tot_lbl.setText(f"إجمالي المتبقي للتجار: {money(sum(d['remaining'] for d in rows))}")

    @safe
    def add(self):
        qd = self.mday.date()
        services.add_merchant_debt(self.user.id, self.mname.text(), self.mtotal.value(), self.mpaid.value(),
                                   date(qd.year(), qd.month(), qd.day()), self.mnote.text())
        self.mname.clear()
        self.mtotal.setValue(0)
        self.mpaid.setValue(0)
        self.mnote.clear()
        self.load()

    @safe
    def pay(self, row):
        d = QDialog(self)
        d.setWindowTitle(f"سداد دفعة - {row['merchant']}")
        lay = QVBoxLayout(d)
        lay.addWidget(QLabel(f"المتبقي: {money(row['remaining'])}"))
        sp = QDoubleSpinBox()
        sp.setRange(0.01, row["remaining"])
        sp.setValue(row["remaining"])
        lay.addWidget(sp)
        lay.addLayout(button_row(d, "تأكيد السداد"))
        if d.exec() == QDialog.Accepted:
            services.pay_merchant_debt(self.user.id, row["id"], sp.value())
            self.load()

    @safe
    def delete(self):
        did = selected_id(self.table)
        if did and ask(self, "حذف سجل الدين المحدد؟"):
            services.delete_merchant_debt(self.user.id, did)
            self.load()


class DailyDeductionDialog(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("💸 تسجيل خصم يومي من الربح")
        self.setMinimumWidth(420)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.amount = QDoubleSpinBox()
        self.amount.setRange(0.01, 100_000_000)
        self.amount.setDecimals(2)
        self.amount.setValue(150.0)
        self.purpose = QComboBox()
        self.purpose.setEditable(True)
        self.purpose.addItems(["إيجار", "كهرباء", "جمعية", "مياه", "إنترنت", "رواتب", "أخرى"])
        self.day = QDateEdit(QDate.currentDate())
        self.day.setCalendarPopup(True)
        self.note = QLineEdit()
        self.note.setPlaceholderText("ملاحظة إضافية (اختياري)")
        form.addRow("المبلغ المخصوم من الربح", self.amount)
        form.addRow("الغرض", self.purpose)
        form.addRow("التاريخ", self.day)
        form.addRow("ملاحظة", self.note)
        lay.addLayout(form)
        lay.addLayout(button_row(self, "خصم وتسجيل"))

    def accept(self):
        try:
            qd = self.day.date()
            services.add_daily_deduction(
                self.user.id, self.amount.value(), self.purpose.currentText(),
                date(qd.year(), qd.month(), qd.day()), self.note.text()
            )
        except ServiceError as e:
            warn(self, str(e))
            return
        super().accept()


class FollowUpDialog(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("💬 متابعة رضا العملاء (بعد 12 ساعة من استلام الفاتورة)")
        self.setMinimumSize(780, 460)
        lay = QVBoxLayout(self)
        lay.addWidget(muted("العملاء الذين مرّ 12 ساعة أو أكثر على استلامهم الفاتورة عبر واتساب:"))
        self.table = make_table(["رقم الفاتورة", "العميل", "واتساب", "إرسال الفاتورة", "إرسال المتابعة", "تخطي"])
        lay.addWidget(self.table, 1)
        close_btn = btn("إغلاق", "flat2")
        close_btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close_btn)
        lay.addLayout(row)
        self.load()

    @safe
    def load(self):
        rows = services.due_followups(12)
        fill(self.table, [
            (r["number"], r["customer"], r["whatsapp"], dtstr(r["wa_sent_at"]), "", "")
            for r in rows
        ], [r["id"] for r in rows])
        for idx, r in enumerate(rows):
            sb = btn("📱 إرسال متابعة")
            sb.clicked.connect(lambda *_, inv=r: self.send_one(inv))
            self.table.setCellWidget(idx, 4, sb)
            sk = btn("تخطي", "flat2")
            sk.clicked.connect(lambda *_, iid=r["id"]: self.skip_one(iid))
            self.table.setCellWidget(idx, 5, sk)

    @safe
    def send_one(self, inv):
        open_whatsapp(inv["whatsapp"], services.followup_whatsapp_message(inv))
        services.mark_followup_sent(self.user.id, inv["id"])
        self.load()

    @safe
    def skip_one(self, iid):
        services.mark_followup_sent(self.user.id, iid)
        self.load()

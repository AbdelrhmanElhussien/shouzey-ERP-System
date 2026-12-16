"""Merchant Debts ('عليك ليهم') page."""
from datetime import date
from urllib.parse import quote

from PySide6.QtCore import QDate, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDateEdit, QDialog, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QProgressBar, QScrollArea, QTabWidget, QVBoxLayout, QWidget)

from .. import services
from .pages_a import page_layout
from .widgets import (Card, StatCard, ask, bind, btn, button_row, dtstr, fill, info, make_table, money, muted,
                      open_whatsapp, safe, warn)


class MerchantDebtCard(Card):
    def __init__(self, d, user, refresh_cb):
        super().__init__()
        self.d, self.user, self.refresh_cb = d, user, refresh_cb
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(10)

        head = QHBoxLayout()
        title = QLabel(f"<b>{d['merchant']}</b>" + (f"  —  📞 {d['phone']}" if d["phone"] else ""))
        title.setStyleSheet("font-size:17px;")
        head.addWidget(title)
        if d["due_date"]:
            days = (d["due_date"] - date.today()).days
            due_txt = f"الاستحقاق: {d['due_date'].strftime('%Y-%m-%d')}"
            if days < 0:
                due_lbl = QLabel(f"⚠️ متأخر {abs(days)} يوم ({due_txt})")
                due_lbl.setStyleSheet("color:#D6254F;font-weight:bold;")
            elif days == 0:
                due_lbl = QLabel(f"🔔 يستحق اليوم ({due_txt})")
                due_lbl.setStyleSheet("color:#D6254F;font-weight:bold;")
            else:
                due_lbl = muted(f"📅 {due_txt} (باقي {days} يوم)")
            head.addWidget(due_lbl)
        head.addStretch()

        pay_btn = btn("💰 سدد جزء")
        inc_btn = btn("➕ زود دين", "flat2")
        wa_btn = btn("📱 واتساب", "flat2")
        del_btn = btn("حذف", "danger")
        bind(pay_btn, self.pay_part)
        bind(inc_btn, self.increase_debt)
        bind(wa_btn, self.send_whatsapp)
        bind(del_btn, self.delete_debt)
        for b in (pay_btn, inc_btn, wa_btn, del_btn):
            head.addWidget(b)
        outer.addLayout(head)

        inner_scroll = QScrollArea()
        inner_scroll.setWidgetResizable(True)
        inner_scroll.setMaximumHeight(250 if d["payments"] else 130)
        body = QWidget()
        body.setStyleSheet("background:transparent;")
        v = QVBoxLayout(body)
        v.setContentsMargins(0, 0, 4, 0)
        v.setSpacing(8)

        if d["note"]:
            v.addWidget(muted(f"📦 {d['note']}"))

        nums = QHBoxLayout()
        for label, val, col in (
            ("المبلغ الأصلي", money(d["total"]), "#1F2330"),
            ("سددت كام", money(d["paid"]), "#00C896"),
            ("الباقي عليك", money(d["remaining"]), "#FF2E63"),
        ):
            lb = QLabel(f"{label}: <b style='color:{col};font-size:15px;'>{val}</b>")
            nums.addWidget(lb)
        nums.addStretch()
        v.addLayout(nums)

        pct = int(round((d["paid"] / d["total"]) * 100)) if d["total"] > 0 else 0
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(min(100, max(0, pct)))
        bar.setFormat(f"سددت {pct}% من الدين")
        bar.setTextVisible(True)
        bar.setFixedHeight(22)
        bar.setStyleSheet(
            "QProgressBar{background:#EEF0F6;border-radius:10px;text-align:center;font-weight:bold;}"
            "QProgressBar::chunk{background:#00C896;border-radius:10px;}"
        )
        v.addWidget(bar)

        if d["payments"]:
            v.addWidget(muted("سجل الدفعات والحركات:"))
            pt = make_table(["التاريخ", "العملية", "المبلغ", "المسؤول", "ملاحظة"])
            pt.setFixedHeight(max(110, 44 + len(d["payments"]) * 40))
            fill(pt, [
                (dtstr(p["date"]), "سداد" if p["kind"] == "payment" else "زيادة دين",
                 money(p["amount"]), p["user"], p["note"])
                for p in d["payments"]
            ])
            v.addWidget(pt)

        inner_scroll.setWidget(body)
        outer.addWidget(inner_scroll)

    @safe
    def pay_part(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"💰 سداد جزء — {self.d['merchant']}")
        dlg.setMinimumWidth(380)
        lay = QVBoxLayout(dlg)
        form = QFormLayout()
        sp = QDoubleSpinBox()
        sp.setRange(0.01, self.d["remaining"])
        sp.setDecimals(2)
        sp.setValue(self.d["remaining"])
        note = QLineEdit()
        note.setPlaceholderText("مثال: كاش / إنستاباي")
        form.addRow(f"المبلغ (المتبقي {money(self.d['remaining'])})", sp)
        form.addRow("ملاحظة", note)
        lay.addLayout(form)
        lay.addLayout(button_row(dlg, "تأكيد السداد"))
        if dlg.exec() == QDialog.Accepted:
            res = services.pay_merchant_debt(self.user.id, self.d["id"], sp.value(), note.text())
            if res["finished"]:
                info(self, f"خلصت دين {res['merchant']} 🎉")
            else:
                info(self, f"تم تسجيل السداد.\nالمتبقي عليك: {money(res['remaining'])}")
            self.refresh_cb()

    @safe
    def increase_debt(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"➕ زيادة دين — {self.d['merchant']}")
        dlg.setMinimumWidth(400)
        lay = QVBoxLayout(dlg)
        form = QFormLayout()
        sp = QDoubleSpinBox()
        sp.setRange(0.01, 100_000_000)
        sp.setDecimals(2)
        note = QLineEdit()
        note.setPlaceholderText("تفاصيل البضاعة الجديدة")
        due = QDateEdit(QDate(self.d["due_date"].year, self.d["due_date"].month, self.d["due_date"].day)
                        if self.d["due_date"] else QDate.currentDate().addDays(14))
        due.setCalendarPopup(True)
        form.addRow("المبلغ الإضافي", sp)
        form.addRow("ملاحظة البضاعة", note)
        form.addRow("تاريخ الاستحقاق", due)
        lay.addLayout(form)
        lay.addLayout(button_row(dlg, "إضافة"))
        if dlg.exec() == QDialog.Accepted:
            qd = due.date()
            services.increase_merchant_debt(self.user.id, self.d["id"], sp.value(), note.text(),
                                            date(qd.year(), qd.month(), qd.day()))
            self.refresh_cb()

    def send_whatsapp(self):
        phone = (self.d.get("phone") or "").strip()
        if not phone:
            warn(self, "لا يوجد رقم تليفون مسجل لهذا التاجر")
            return
        msg = (
            f"السلام عليكم {self.d['merchant']}\n"
            f"بخصوص الحساب مع *Shouezy*:\n"
            f"- المبلغ الأصلي: {money(self.d['total'])}\n"
            f"- المسدد: {money(self.d['paid'])}\n"
            f"- الباقي علينا: *{money(self.d['remaining'])}*"
        )
        open_whatsapp(phone, msg)

    @safe
    def delete_debt(self):
        if ask(self, f"حذف سجل دين «{self.d['merchant']}»؟"):
            services.delete_merchant_debt(self.user.id, self.d["id"])
            self.refresh_cb()


class MerchantDebtsPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        lay = page_layout(self, "ديون التجار - عليك ليهم")

        top = QHBoxLayout()
        self.total_card = StatCard("إجمالي عليك للتجار", "#FF2E63")
        self.count_card = StatCard("عدد التجار النشطين", "#6C5CE7")
        top.addWidget(self.total_card)
        top.addWidget(self.count_card)
        lay.addLayout(top)

        add_card = Card()
        row = QHBoxLayout(add_card)
        row.setContentsMargins(16, 12, 16, 12)
        self.mname = QLineEdit()
        self.mname.setPlaceholderText("اسم التاجر / المصنع")
        self.mphone = QLineEdit()
        self.mphone.setPlaceholderText("رقم التليفون")
        self.mtotal = QDoubleSpinBox()
        self.mtotal.setRange(0, 100_000_000)
        self.mtotal.setDecimals(2)
        self.mtotal.setPrefix("المبلغ: ")
        self.mdue = QDateEdit(QDate.currentDate().addDays(14))
        self.mdue.setCalendarPopup(True)
        self.mnote = QLineEdit()
        self.mnote.setPlaceholderText("ملاحظة البضاعة (مثال: 50 قطعة شوز رانر - فاتورة 12)")
        add_btn = btn("➕ إضافة دين")
        bind(add_btn, self.add_debt)
        for w in (self.mname, self.mphone, self.mtotal, QLabel("الاستحقاق:"), self.mdue):
            row.addWidget(w)
        row.addWidget(self.mnote, 1)
        row.addWidget(add_btn)
        lay.addWidget(add_card)

        self.tabs = QTabWidget()
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.tabs.addTab(self.scroll, "📒 الديون الحالية")

        self.log_table = make_table(["التاريخ", "التاجر", "العملية", "المبلغ", "المسؤول", "ملاحظة"])
        self.tabs.addTab(self.log_table, "🧾 السجل العام للدفعات")
        lay.addWidget(self.tabs, 1)

    @safe
    def add_debt(self):
        qd = self.mdue.date()
        services.add_merchant_debt(
            self.user.id, self.mname.text(), self.mtotal.value(), 0,
            date.today(), self.mnote.text(), self.mphone.text(),
            date(qd.year(), qd.month(), qd.day())
        )
        self.mname.clear()
        self.mphone.clear()
        self.mtotal.setValue(0)
        self.mnote.clear()
        self.refresh()

    @safe
    def refresh(self):
        debts = services.list_merchant_debts()
        self.total_card.set(money(sum(d["remaining"] for d in debts)))
        self.count_card.set(str(len(debts)))

        body = QWidget()
        body.setObjectName("page")
        v = QVBoxLayout(body)
        v.setSpacing(12)
        for d in debts:
            v.addWidget(MerchantDebtCard(d, self.user, self.refresh))
        if not debts:
            v.addWidget(muted("لا توجد ديون تجار حالياً."))
        v.addStretch()
        self.scroll.setWidget(body)

        pays = services.list_merchant_payments()
        fill(self.log_table, [
            (dtstr(p["date"]), p["merchant"], "سداد" if p["kind"] == "payment" else "زيادة دين",
             money(p["amount"]), p["user"], p["note"])
            for p in pays
        ])

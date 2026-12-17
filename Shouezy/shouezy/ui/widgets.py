"""Shared widgets and helpers."""
import functools
import logging
import os
from urllib.parse import quote

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPainter, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
                               QHeaderView, QLabel, QMessageBox, QPushButton, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from .. import services
from ..config import IMAGES
from ..services import ServiceError


def money(x):
    x = float(x or 0)
    sign = "\u200e-" if x < -0.004 else ""
    ax = abs(x)
    num = f"{ax:,.0f}" if abs(ax - round(ax)) < 0.005 else f"{ax:,.2f}"
    return f"{sign}{num} ج.م"


def dtstr(d):
    return d.strftime("%Y-%m-%d %H:%M") if d else ""


def _box(parent, icon, title, text):
    m = QMessageBox(parent)
    m.setWindowTitle(title)
    m.setText(text)
    m.setIcon(icon)
    return m


def info(parent, text, title="تم"):
    m = _box(parent, QMessageBox.Information, title, text)
    m.addButton("حسناً", QMessageBox.AcceptRole)
    m.exec()


def warn(parent, text, title="تنبيه"):
    m = _box(parent, QMessageBox.Warning, title, text)
    m.addButton("حسناً", QMessageBox.AcceptRole)
    m.exec()


def ask(parent, text, title="تأكيد"):
    m = _box(parent, QMessageBox.Question, title, text)
    yes = m.addButton("نعم", QMessageBox.YesRole)
    m.addButton("لا", QMessageBox.NoRole)
    m.exec()
    return m.clickedButton() is yes


def safe(fn):
    """Show friendly errors instead of crashing."""
    @functools.wraps(fn)
    def wrapper(*a, **k):
        try:
            return fn(*a, **k)
        except ServiceError as e:
            warn(None, str(e))
        except Exception as e:  # noqa
            logging.exception("Unhandled error")
            warn(None, f"حدث خطأ غير متوقع:\n{e}", "خطأ")
    return wrapper


def bind(button, fn):
    button.clicked.connect(lambda *_: fn())


def btn(text, kind="primary"):
    b = QPushButton(text)
    b.setProperty("kind", kind)
    b.setCursor(Qt.PointingHandCursor)
    return b


def title_label(text):
    lb = QLabel(text)
    lb.setObjectName("title")
    return lb


def muted(text):
    lb = QLabel(text)
    lb.setObjectName("muted")
    return lb


class Card(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        e = QGraphicsDropShadowEffect(self)
        e.setBlurRadius(24)
        e.setOffset(0, 4)
        e.setColor(QColor(20, 20, 50, 30))
        self.setGraphicsEffect(e)


class StatCard(Card):
    def __init__(self, title, color):
        super().__init__()
        self.color = color
        self.base_title = title
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        self.t = QLabel(title)
        self.t.setObjectName("muted")
        self.v = QLabel("0")
        self.v.setStyleSheet(f"font-size:24px;font-weight:bold;color:{color};")
        lay.addWidget(self.t)
        lay.addWidget(self.v)

    def set(self, text, danger=False):
        if danger:
            self.setStyleSheet("QFrame#card{background:#FFE5EA;border:2px solid #FF2E63;border-radius:20px;}")
            self.t.setText(f"⚠️ {self.base_title} (خسارة)")
            self.t.setStyleSheet("color:#D6254F;font-weight:bold;")
            self.v.setStyleSheet("font-size:24px;font-weight:bold;color:#D6254F;")
        else:
            self.setStyleSheet("")
            self.t.setText(self.base_title)
            self.t.setStyleSheet("")
            self.v.setStyleSheet(f"font-size:24px;font-weight:bold;color:{self.color};")
        self.v.setText(text)


def pixmap_for(name, size):
    p = IMAGES / name if name else None
    if p and p.exists():
        pm = QPixmap(str(p))
        if not pm.isNull():
            return pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    pm = QPixmap(size, size)
    pm.fill(QColor("#ECEEF5"))
    pt = QPainter(pm)
    f = QFont()
    f.setPixelSize(int(size * 0.45))
    pt.setFont(f)
    pt.drawText(pm.rect(), Qt.AlignCenter, "👟")
    pt.end()
    return pm


def make_table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(40)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.setAlternatingRowColors(True)
    return t


def fill(t, rows, ids=None):
    t.setRowCount(0)
    for r, row in enumerate(rows):
        t.insertRow(r)
        for c, v in enumerate(row):
            it = QTableWidgetItem(str(v))
            it.setTextAlignment(Qt.AlignCenter)
            if c == 0 and ids is not None:
                it.setData(Qt.UserRole, ids[r])
            t.setItem(r, c, it)


def selected_id(t):
    r = t.currentRow()
    it = t.item(r, 0) if r >= 0 else None
    return it.data(Qt.UserRole) if it else None


def button_row(dialog, ok_text="حفظ"):
    row = QHBoxLayout()
    ok, cancel = btn(ok_text), btn("إلغاء", "flat2")
    ok.clicked.connect(dialog.accept)
    cancel.clicked.connect(dialog.reject)
    row.addStretch()
    row.addWidget(cancel)
    row.addWidget(ok)
    return row


def open_whatsapp(phone, message):
    """Send silently via WhatsApp Cloud API if configured; otherwise open WhatsApp directly."""
    if services.send_whatsapp_api(phone, message):
        info(None, "تم إرسال رسالة الواتساب تلقائياً بنجاح")
        return True
    p = (phone or "").strip()
    if p.startswith("01") and len(p) == 11:
        p = "2" + p
    QApplication.clipboard().setText(message)
    encoded = quote(message)
    if os.name == "nt":
        try:
            os.startfile(f"whatsapp://send?phone={p}&text={encoded}")
            return False
        except OSError:
            pass
    QDesktopServices.openUrl(QUrl(f"https://wa.me/{p}?text={encoded}"))
    return False


def ask_qty(parent, title, label, maximum):
    d = QDialog(parent)
    d.setWindowTitle(title)
    lay = QVBoxLayout(d)
    lay.addWidget(QLabel(label))
    sp = QSpinBox()
    sp.setRange(1, maximum)
    lay.addWidget(sp)
    lay.addLayout(button_row(d, "تأكيد"))
    return sp.value() if d.exec() == QDialog.Accepted else None

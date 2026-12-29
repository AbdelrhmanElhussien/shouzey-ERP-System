"""Shared Modern Light Neon UI components and helpers."""
import functools
import logging
import os
from urllib.parse import quote

from PySide6.QtCore import QElapsedTimer, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from .. import services
from ..config import IMAGES
from ..services import ServiceError
from . import theme as T
from .icons import get_icon, icon_pixmap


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


def _default_icon_color(kind):
    if kind == "primary":
        return T.WHITE
    if kind == "danger":
        return T.DANGER_DARK
    if kind == "success":
        return T.SUCCESS_DARK
    if kind == "mini":
        return T.DARK_NAVY
    return T.MIDDLE_BLUE


def btn(text, kind="primary", icon_name=None, icon_size=16, icon_color=None):
    b = QPushButton(text)
    b.setProperty("kind", kind)
    b.setCursor(Qt.PointingHandCursor)
    if icon_name:
        b.setIcon(get_icon(icon_name, icon_color or _default_icon_color(kind), icon_size))
        b.setIconSize(QSize(icon_size, icon_size))
    return b


def icon_btn(icon_name, tooltip="", kind="mini", size=30, color=None):
    b = btn("", kind, icon_name=icon_name, icon_size=15, icon_color=color)
    b.setFixedSize(size, size)
    if tooltip:
        b.setToolTip(tooltip)
    return b


def search_input(placeholder="ابحث..."):
    e = QLineEdit()
    e.setPlaceholderText(placeholder)
    e.setClearButtonEnabled(True)
    e.addAction(get_icon("search", T.TEXT_MUTED, 16), QLineEdit.LeadingPosition)
    return e


def title_label(text):
    lb = QLabel(text)
    lb.setObjectName("title")
    return lb


def section_label(text, icon_name=None, color=T.PRIMARY_BLUE):
    if not icon_name:
        lb = QLabel(text)
        lb.setObjectName("sectionTitle")
        return lb
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(8)
    ic = QLabel()
    ic.setPixmap(icon_pixmap(icon_name, color, 18))
    lb = QLabel(text)
    lb.setObjectName("cardTitle")
    lb.setStyleSheet(f"font-size:15px;font-weight:bold;color:{T.TEXT_PRIMARY};")
    row.addWidget(ic)
    row.addWidget(lb)
    row.addStretch()
    w = QWidget()
    w.setLayout(row)
    return w


def muted(text):
    lb = QLabel(text)
    lb.setObjectName("muted")
    return lb


def _apply_shadow(widget, rgba=T.SHADOW_CARD, blur=18, y_off=4):
    e = QGraphicsDropShadowEffect(widget)
    e.setBlurRadius(blur)
    e.setOffset(0, y_off)
    e.setColor(QColor(*rgba))
    widget.setGraphicsEffect(e)


class Card(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        _apply_shadow(self, T.SHADOW_CARD, 20, 4)


class StatusBadge(QLabel):
    _MAP = {
        "success": (T.SUCCESS_LIGHT, T.SUCCESS_DARK),
        "warning": (T.WARNING_LIGHT, T.WARNING_DARK),
        "danger": (T.DANGER_LIGHT, T.DANGER_DARK),
        "info": (T.INFO_LIGHT, T.INFO_DARK),
        "neutral": (T.BG_SECONDARY, T.DEEP_INDIGO),
    }

    def __init__(self, text, tone="neutral"):
        super().__init__(text)
        bg, fg = self._MAP.get(tone, self._MAP["neutral"])
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(
            f"background:{bg};color:{fg};border-radius:10px;padding:3px 10px;"
            f"font-size:12px;font-weight:bold;"
        )


class LoaderWidget(QWidget):
    """Smooth native QPainter recreation of the provided Lottie circular arc loader."""

    _LAYERS = (
        # (opacity, mid_end_pct)
        (1.00, 29.9),
        (0.35, 19.9),
        (0.35, 9.9),
        (0.35, 0.0),
    )

    def __init__(self, size=96, color="#0857A0", parent=None):
        super().__init__(parent)
        self._size = size
        self._color = QColor(color)
        self._t = 0.0  # normalized [0, 1) over 2.0s loop
        self._elapsed = QElapsedTimer()
        self.setFixedSize(size, size)
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._advance)

    def showEvent(self, event):
        super().showEvent(event)
        self._elapsed.start()
        if not self._timer.isActive():
            self._timer.start()

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def _advance(self):
        # Wall-clock driven (2.002s loop = 60 frames @ 29.97fps) so speed is consistent on slow/fast PCs
        self._t = (self._elapsed.elapsed() % 2002) / 2002.0
        self.update()

    @staticmethod
    def _ease_in_out(x):
        # Smooth cubic ease approximating Lottie (0.667, 1) / (0.333, 0)
        return x * x * (3.0 - 2.0 * x)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = min(self.width(), self.height())
        scale = s / 124.0
        stroke_w = 25.0 * scale
        dia = 89.152 * scale
        half = dia / 2.0
        cx, cy = self.width() / 2.0, self.height() / 2.0
        rect_x, rect_y = cx - half, cy - half

        # Rotation & trim offset both sweep 0 -> 360 deg over [0, 1)
        rot_deg = self._ease_in_out(self._t) * 360.0
        offset_deg = self._ease_in_out(self._t) * 360.0

        # Trim path phase: 0 -> 0.5 expands, 0.5 -> 1.0 contracts
        if self._t <= 0.5:
            k = self._ease_in_out(self._t / 0.5)
        else:
            k = self._ease_in_out((1.0 - self._t) / 0.5)

        start_pct = 50.1 + (70.1 - 50.1) * k
        for opacity, mid_end in self._LAYERS:
            end_pct = 49.9 + (mid_end - 49.9) * k
            span_pct = start_pct - end_pct
            span_deg = -(span_pct / 100.0) * 360.0
            start_deg = 90.0 - rot_deg - offset_deg - (end_pct / 100.0) * 360.0

            c = QColor(self._color)
            c.setAlphaF(opacity)
            pen = QPen(c, stroke_w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawArc(int(rect_x), int(rect_y), int(dia), int(dia),
                      int(start_deg * 16), int(span_deg * 16))
        p.end()


class EmptyState(QWidget):
    def __init__(self, text="لا توجد بيانات لعرضها حالياً", icon_name="inbox"):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setContentsMargins(16, 28, 16, 28)
        lay.setSpacing(10)
        ic = QLabel()
        ic.setAlignment(Qt.AlignCenter)
        ic.setPixmap(icon_pixmap(icon_name, T.TEXT_MUTED, 36, 1.5))
        lb = QLabel(text)
        lb.setAlignment(Qt.AlignCenter)
        lb.setStyleSheet(f"color:{T.TEXT_MUTED};font-size:13px;font-weight:500;")
        lay.addWidget(ic)
        lay.addWidget(lb)


class NotificationCard(QFrame):
    _TONES = {
        "warning": (T.WARNING_LIGHT, "#FDE68A", T.WARNING_DARK),
        "danger": (T.DANGER_LIGHT, "#FECDD3", T.DANGER_DARK),
        "info": (T.INFO_LIGHT, "#BAE6FD", T.INFO_DARK),
        "success": (T.SUCCESS_LIGHT, "#A7F3D0", T.SUCCESS_DARK),
        "neutral": (T.BG_SECONDARY, T.BORDER, T.DEEP_INDIGO),
    }

    def __init__(self, text="", tone="info", icon_name="bell", action_text=None, on_action=None):
        super().__init__()
        self.lay = QHBoxLayout(self)
        self.lay.setContentsMargins(14, 10, 14, 10)
        self.lay.setSpacing(10)
        self.ic = QLabel()
        self.lbl = QLabel(text)
        self.lbl.setWordWrap(True)
        self.lay.addWidget(self.ic)
        self.lay.addWidget(self.lbl, 1)
        self.action_btn = None
        if action_text and on_action:
            self.action_btn = btn(action_text, "primary", icon_name=icon_name, icon_size=15)
            bind(self.action_btn, on_action)
            self.lay.addWidget(self.action_btn)
        self.set_state(text, tone, icon_name)

    def set_state(self, text, tone="info", icon_name="bell"):
        bg, bd, fg = self._TONES.get(tone, self._TONES["info"])
        self.setStyleSheet(
            f"QFrame{{background:{bg};border:1px solid {bd};border-radius:{T.RADIUS_MD}px;}}"
        )
        self.ic.setPixmap(icon_pixmap(icon_name, fg, 18))
        self.lbl.setText(text)
        self.lbl.setStyleSheet(f"color:{fg};font-weight:600;border:none;background:transparent;")


def _hex_to_soft_bg(hex_color, alpha=26):
    c = QColor(hex_color)
    return f"rgba({c.red()},{c.green()},{c.blue()},{alpha / 255:.2f})"


class StatCard(Card):
    def __init__(self, title, color=T.PRIMARY_BLUE, icon_name=None):
        super().__init__()
        self.color = color
        self.base_title = title
        self.icon_name = icon_name
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setSpacing(4)
        self.t = QLabel(title)
        self.t.setStyleSheet(f"font-size:13px;font-weight:600;color:{T.TEXT_SECONDARY};border:none;background:transparent;")
        self.v = QLabel("0")
        self.v.setStyleSheet(f"font-size:22px;font-weight:bold;color:{T.TEXT_PRIMARY};border:none;background:transparent;")
        text_col.addWidget(self.t)
        text_col.addWidget(self.v)
        lay.addLayout(text_col, 1)

        self.badge = None
        if icon_name:
            self.badge = QLabel()
            self.badge.setFixedSize(44, 44)
            self.badge.setAlignment(Qt.AlignCenter)
            self.badge.setStyleSheet(
                f"background:{_hex_to_soft_bg(color, 30)};border-radius:12px;border:none;"
            )
            self.badge.setPixmap(icon_pixmap(icon_name, color, 22))
            lay.addWidget(self.badge, 0, Qt.AlignTop)

    def set(self, text, danger=False):
        if danger:
            self.setObjectName("cardDanger")
            self.setStyleSheet(
                f"QFrame#cardDanger{{background:{T.DANGER_LIGHT};border:2px solid {T.DANGER};"
                f"border-radius:{T.RADIUS_LG}px;}}"
            )
            self.t.setText(f"{self.base_title} (خسارة)")
            self.t.setStyleSheet(
                f"font-size:13px;font-weight:bold;color:{T.DANGER_DARK};border:none;background:transparent;"
            )
            self.v.setStyleSheet(
                f"font-size:22px;font-weight:bold;color:{T.DANGER_DARK};border:none;background:transparent;"
            )
            if self.badge:
                self.badge.setStyleSheet("background:#FECDD3;border-radius:12px;border:none;")
                self.badge.setPixmap(icon_pixmap("triangle-alert", T.DANGER_DARK, 22))
        else:
            self.setObjectName("card")
            self.setStyleSheet("")
            self.t.setText(self.base_title)
            self.t.setStyleSheet(
                f"font-size:13px;font-weight:600;color:{T.TEXT_SECONDARY};border:none;background:transparent;"
            )
            self.v.setStyleSheet(
                f"font-size:22px;font-weight:bold;color:{T.TEXT_PRIMARY};border:none;background:transparent;"
            )
            if self.badge and self.icon_name:
                self.badge.setStyleSheet(
                    f"background:{_hex_to_soft_bg(self.color, 30)};border-radius:12px;border:none;"
                )
                self.badge.setPixmap(icon_pixmap(self.icon_name, self.color, 22))
        self.style().unpolish(self)
        self.style().polish(self)
        self.v.setText(text)


class BarChartWidget(QWidget):
    """Lightweight horizontal bar chart built on QPainter using real report data."""

    def __init__(self, accent_start=T.NEON_BLUE, accent_end=T.ELECTRIC_PURPLE):
        super().__init__()
        self._items = []  # list of (label, value, value_text)
        self._c1 = QColor(accent_start)
        self._c2 = QColor(accent_end)
        self.setMinimumHeight(130)

    def set_data(self, items):
        self._items = list(items[:6])
        self.setMinimumHeight(max(120, len(self._items) * 38 + 20))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._items:
            p.setPen(QColor(T.TEXT_MUTED))
            p.drawText(self.rect(), Qt.AlignCenter, "لا توجد بيانات لعرضها حالياً")
            p.end()
            return
        max_val = max(v for _, v, _ in self._items) or 1.0
        w = self.width()
        row_h = 34
        y = 8
        font = p.font()
        font.setPointSize(9)
        p.setFont(font)
        for label, val, val_text in self._items:
            p.setPen(QColor(T.TEXT_PRIMARY))
            p.drawText(w // 2, y, w // 2 - 4, 16, Qt.AlignRight | Qt.AlignVCenter, str(label))
            p.setPen(QColor(T.TEXT_SECONDARY))
            p.drawText(4, y, w // 2 - 8, 16, Qt.AlignLeft | Qt.AlignVCenter, str(val_text))
            bar_y = y + 19
            bar_w = w - 8
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(T.BG_SECONDARY))
            p.drawRoundedRect(4, bar_y, bar_w, 8, 4, 4)
            fill_w = max(8, int(bar_w * (max(0.0, val) / max_val))) if val > 0 else 0
            if fill_w:
                grad = QLinearGradient(4, 0, 4 + bar_w, 0)
                grad.setColorAt(0, self._c1)
                grad.setColorAt(1, self._c2)
                p.setBrush(grad)
                p.drawRoundedRect(w - 4 - fill_w, bar_y, fill_w, 8, 4, 4)
            y += row_h
        p.end()


def circular_logo_pixmap(path, size):
    """Render store logo (or brand badge if none) as a crisp circle."""
    out = QPixmap(size, size)
    out.fill(Qt.transparent)
    pt = QPainter(out)
    pt.setRenderHint(QPainter.Antialiasing)
    pt.setRenderHint(QPainter.SmoothPixmapTransform)
    clip = QPainterPath()
    clip.addEllipse(0, 0, size, size)
    pt.setClipPath(clip)
    src = QPixmap(path) if path else QPixmap()
    if not src.isNull():
        scaled = src.scaled(size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        x = (size - scaled.width()) // 2
        y = (size - scaled.height()) // 2
        pt.drawPixmap(x, y, scaled)
    else:
        grad = QLinearGradient(0, 0, size, size)
        grad.setColorAt(0, QColor(T.PRIMARY_BLUE))
        grad.setColorAt(0.55, QColor(T.MIDDLE_BLUE))
        grad.setColorAt(1, QColor(T.PRIMARY_PURPLE))
        pt.fillRect(0, 0, size, size, grad)
        ic_sz = int(size * 0.5)
        ic = icon_pixmap("shopping-cart", T.WHITE, ic_sz)
        pt.drawPixmap((size - ic_sz) // 2, (size - ic_sz) // 2, ic)
    pt.end()
    return out


def apply_app_icon(app=None):
    """Set the circular store logo as the application & taskbar icon across all windows."""
    inst = app or QApplication.instance()
    if not inst:
        return
    path = services.get_logo_path()
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(circular_logo_pixmap(path, sz))
    # Also write a native multi-size .ico file for reliable Windows taskbar rendering
    try:
        from PIL import Image
        from PySide6.QtCore import QBuffer, QIODevice
        from ..config import DATA
        ico_path = DATA / "app_icon.ico"
        pm = circular_logo_pixmap(path, 256)
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        pm.save(buf, "PNG")
        import io
        pil_img = Image.open(io.BytesIO(bytes(buf.data()))).convert("RGBA")
        pil_img.save(ico_path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        native_icon = QIcon(str(ico_path))
        if not native_icon.isNull():
            icon = native_icon
    except Exception:
        pass
    inst.setWindowIcon(icon)
    for w in inst.topLevelWidgets():
        w.setWindowIcon(icon)


def pixmap_for(name, size):
    p = IMAGES / name if name else None
    if p and p.exists():
        pm = QPixmap(str(p))
        if not pm.isNull():
            return pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    pm = QPixmap(size, size)
    pm.fill(QColor(T.BG_SECONDARY))
    pt = QPainter(pm)
    pt.setRenderHint(QPainter.Antialiasing)
    ic = icon_pixmap("package", T.TEXT_MUTED, int(size * 0.42), 1.6)
    x = (size - int(size * 0.42)) // 2
    y = (size - int(size * 0.42)) // 2
    pt.drawPixmap(x, y, ic)
    pt.end()
    return pm


def make_table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(44)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.setAlternatingRowColors(True)
    t.setShowGrid(False)
    t.setMinimumHeight(150)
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


def button_row(dialog, ok_text="حفظ", cancel_text="إلغاء", ok_icon="save"):
    row = QHBoxLayout()
    row.setSpacing(10)
    ok = btn(ok_text, "primary", icon_name=ok_icon)
    cancel = btn(cancel_text, "flat2")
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
    d.setMinimumWidth(340)
    lay = QVBoxLayout(d)
    lay.setContentsMargins(20, 20, 20, 20)
    lay.setSpacing(12)
    lay.addWidget(QLabel(label))
    sp = QSpinBox()
    sp.setRange(1, maximum)
    lay.addWidget(sp)
    lay.addLayout(button_row(d, "تأكيد", ok_icon="circle-check"))
    return sp.value() if d.exec() == QDialog.Accepted else None

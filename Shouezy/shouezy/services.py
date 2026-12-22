"""Business logic: auth, users, inventory, sales, returns, expenses, reports, backup."""
import calendar
import json
import logging
import os
import re
import shutil
import sqlite3
import string
import urllib.error
import urllib.request
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path

from PIL import Image
from sqlalchemy import func
from sqlalchemy.orm import joinedload, selectinload

from .config import (BACKUPS, BASE, COLORS, DATA, DB_PATH, EXPENSE_CATS, IMAGES, LOCAL_BACKUPS, LOW_STOCK,
                     LOYALTY_DISCOUNT_PCT, LOYALTY_POINTS_PER_ITEM, LOYALTY_REDEEM_POINTS, PAYMENTS, ROLE_ADMIN,
                     ROLE_EMP, SIZES)
from .database import (Activity, CustomerLoyalty, DailyDeduction, Expense, Invoice, InvoiceItem, MerchantDebt,
                       MerchantDebtPayment, Product, ReturnRec, Setting, User, Variant, engine, session_scope)
from .security import hash_password, verify_password


class ServiceError(Exception):
    """Validation / business error with an Arabic message for the user."""


def _log(s, uid, action):
    s.add(Activity(user_id=uid, action=action, date=datetime.now()))


def _num(v, name, minimum=0.0):
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ServiceError(f"قيمة غير صالحة: {name}")
    if x < minimum:
        raise ServiceError(f"قيمة غير صالحة: {name}")
    return x


def _require_admin(s, uid):
    u = s.get(User, uid)
    if not u or u.role != ROLE_ADMIN:
        raise ServiceError("هذه العملية للمدير فقط")


# ---------------------------------------------------------------- settings
def get_setting(key, default=None):
    with session_scope() as s:
        r = s.get(Setting, key)
        return r.value if r else default


def set_setting(key, value):
    with session_scope() as s:
        r = s.get(Setting, key)
        if r:
            r.value = value
        else:
            s.add(Setting(key=key, value=value))


def clear_session():
    set_setting("session_user", "")


def set_logo(src):
    try:
        img = Image.open(src).convert("RGBA")
        img.thumbnail((600, 300))
        img.save(DATA / "logo.png")
    except Exception:
        raise ServiceError("تعذر قراءة ملف الصورة")
    set_setting("logo", "logo.png")


def get_logo_path():
    name = get_setting("logo")
    p = DATA / name if name else None
    return str(p) if p and p.exists() else None


def set_splash_video(src):
    ext = os.path.splitext(src)[1].lower()
    if ext not in (".mp4", ".mov", ".avi", ".webm", ".mkv"):
        raise ServiceError("صيغة الفيديو غير مدعومة (استخدم mp4 / mov / webm / avi / mkv)")
    dst = DATA / f"splash{ext}"
    shutil.copyfile(src, dst)
    set_setting("splash_video", dst.name)
    return str(dst)


def get_splash_video_path():
    name = get_setting("splash_video")
    if name:
        p = DATA / name
        if p.exists():
            return str(p)
    for folder in (DATA, BASE):
        for ext in (".mp4", ".mov", ".webm", ".avi", ".mkv"):
            p = folder / f"splash{ext}"
            if p.exists():
                return str(p)
    return None


# -------------------------------------------------------------------- auth
def authenticate(username, password):
    with session_scope() as s:
        u = s.query(User).filter_by(username=(username or "").strip(), active=True).first()
        if not u or not verify_password(password or "", u.password_hash):
            raise ServiceError("اسم المستخدم أو كلمة المرور غير صحيحة")
        _log(s, u.id, "تسجيل دخول")
        return u


def get_user(uid):
    with session_scope() as s:
        u = s.get(User, int(uid))
        return u if u and u.active else None


def logout(uid):
    with session_scope() as s:
        _log(s, uid, "تسجيل خروج")
    clear_session()
    auto_backup()


def change_password(uid, new, confirm):
    if new != confirm:
        raise ServiceError("كلمتا المرور غير متطابقتين")
    if len(new) < 6:
        raise ServiceError("كلمة المرور يجب ألا تقل عن 6 أحرف")
    if new == "shouezy123":
        raise ServiceError("اختر كلمة مرور مختلفة عن الافتراضية")
    with session_scope() as s:
        u = s.get(User, uid)
        u.password_hash = hash_password(new)
        u.must_change = False
        _log(s, uid, "تغيير كلمة المرور")


# ------------------------------------------------------------------- users
def list_users():
    with session_scope() as s:
        return s.query(User).filter_by(active=True).order_by(User.id).all()


def save_user(actor_id, uid, name, username, password, role):
    name, username, password = (name or "").strip(), (username or "").strip(), password or ""
    if not name or not username:
        raise ServiceError("الاسم واسم المستخدم مطلوبان")
    if role not in (ROLE_ADMIN, ROLE_EMP):
        raise ServiceError("الصلاحية غير صالحة")
    with session_scope() as s:
        if s.query(User).filter(User.username == username, User.id != (uid or 0)).first():
            raise ServiceError("اسم المستخدم مستخدم بالفعل")
        if uid:
            u = s.get(User, uid)
            if u.role == ROLE_ADMIN and role != ROLE_ADMIN and \
                    s.query(User).filter_by(role=ROLE_ADMIN, active=True).count() <= 1:
                raise ServiceError("لا يمكن إزالة صلاحية آخر مدير")
        else:
            if not password:
                raise ServiceError("كلمة المرور مطلوبة للموظف الجديد")
            u = User()
            s.add(u)
        if password:
            if len(password) < 4:
                raise ServiceError("كلمة المرور يجب ألا تقل عن 4 أحرف")
            u.password_hash = hash_password(password)
            u.must_change = False
        u.name, u.username, u.role = name, username, role
        s.flush()
        _log(s, actor_id, f"{'تعديل' if uid else 'إضافة'} حساب: {name}")
        return u


def delete_user(actor_id, uid):
    with session_scope() as s:
        _require_admin(s, actor_id)
        u = s.get(User, uid)
        if uid == actor_id:
            raise ServiceError("لا يمكنك حذف حسابك الحالي")
        if u.role == ROLE_ADMIN and s.query(User).filter_by(role=ROLE_ADMIN, active=True).count() <= 1:
            raise ServiceError("لا يمكن حذف آخر مدير")
        u.active = False
        u.username = f"{u.username}#deleted{u.id}"
        _log(s, actor_id, f"حذف حساب: {u.name}")


# ---------------------------------------------------------------- products
def store_image(src):
    try:
        img = Image.open(src)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, "white")
            bg.paste(img, mask=img.split()[3])
            img = bg
        else:
            img = img.convert("RGB")
        img.thumbnail((700, 700))
        name = uuid.uuid4().hex + ".jpg"
        img.save(IMAGES / name, quality=88)
        return name
    except Exception:
        raise ServiceError("الصورة غير صالحة")


def list_products(search=""):
    with session_scope() as s:
        s.query(Variant).filter(Variant.qty <= 0).delete(synchronize_session=False)
        q = s.query(Product).options(selectinload(Product.variants)).filter_by(active=True)
        if search.strip():
            q = q.filter(Product.name.like(f"%{search.strip()}%"))
        prods = q.order_by(Product.id.desc()).all()
        active = []
        for p in prods:
            if sum(v.qty for v in p.variants) <= 0:
                p.active = False
            else:
                active.append(p)
        return active


def _check_stock(stock):
    for (color, size), qty in stock.items():
        if color not in COLORS or size not in SIZES or qty < 0:
            raise ServiceError("بيانات المخزون غير صالحة")


def create_product(actor, name, buy, sell, image_src, stock):
    name = (name or "").strip()
    if not name:
        raise ServiceError("اسم الموديل مطلوب")
    buy, sell = _num(buy, "سعر الشراء"), _num(sell, "سعر البيع")
    if sell <= 0:
        raise ServiceError("سعر البيع يجب أن يكون أكبر من صفر")
    _check_stock(stock)
    image = store_image(image_src) if image_src else None
    with session_scope() as s:
        _require_admin(s, actor)
        if s.query(Product).filter_by(name=name, active=True).first():
            raise ServiceError("يوجد موديل بنفس الاسم")
        p = Product(name=name, purchase_price=buy, selling_price=sell, image=image)
        for (color, size), qty in stock.items():
            if qty > 0:
                p.variants.append(Variant(color=color, size=size, qty=int(qty)))
        s.add(p)
        _log(s, actor, f"إضافة موديل: {name}")
        return p


def update_product(actor, pid, name, buy, sell, image_src=None):
    name = (name or "").strip()
    if not name:
        raise ServiceError("اسم الموديل مطلوب")
    sell = _num(sell, "سعر البيع")
    if sell <= 0:
        raise ServiceError("سعر البيع يجب أن يكون أكبر من صفر")
    with session_scope() as s:
        p = s.get(Product, pid)
        if s.query(Product).filter(Product.name == name, Product.active.is_(True), Product.id != pid).first():
            raise ServiceError("يوجد موديل بنفس الاسم")
        if buy is not None:  # employees cannot see/modify the purchase price
            _require_admin(s, actor)
            p.purchase_price = _num(buy, "سعر الشراء")
        p.name, p.selling_price = name, sell
        if image_src:
            p.image = store_image(image_src)
        _log(s, actor, f"تعديل موديل: {name}")


def set_image(actor, pid, src):
    image = store_image(src)
    with session_scope() as s:
        p = s.get(Product, pid)
        p.image = image
        _log(s, actor, f"تغيير صورة: {p.name}")


def add_stock(actor, pid, stock):
    _check_stock(stock)
    with session_scope() as s:
        p = s.get(Product, pid)
        for (color, size), qty in stock.items():
            if qty <= 0:
                continue
            v = s.query(Variant).filter_by(product_id=pid, color=color, size=size).first()
            if v:
                v.qty += int(qty)
            else:
                s.add(Variant(product_id=pid, color=color, size=size, qty=int(qty)))
            _log(s, actor, f"إضافة مخزون {p.name} ({color} - {size}): +{int(qty)}")


def _archive_if_empty(s, actor, product):
    """Soft-delete product automatically when its total stock reaches 0."""
    if not product or not product.active:
        return False
    total = s.query(func.coalesce(func.sum(Variant.qty), 0)).filter_by(product_id=product.id).scalar()
    if total <= 0:
        product.active = False
        _log(s, actor, f"حذف موديل تلقائياً لنفاد الكمية: {product.name}")
        return True
    return False


def set_qty(actor, vid, qty):
    if qty < 0:
        raise ServiceError("لا يمكن أن تكون الكمية سالبة")
    with session_scope() as s:
        v = s.get(Variant, vid)
        if not v:
            return True
        p = v.product
        old = v.qty
        if int(qty) <= 0:
            _log(s, actor, f"حذف مقاس {v.size} ({v.color}) من {p.name} تلقائياً لنفاد الكمية ({old} ← 0)")
            s.delete(v)
            s.flush()
            _archive_if_empty(s, actor, p)
            return True
        v.qty = int(qty)
        _log(s, actor, f"تعديل كمية {p.name} ({v.color} - {v.size}): {old} ← {int(qty)}")
        s.flush()
        return _archive_if_empty(s, actor, p)


def delete_variant(actor, vid):
    with session_scope() as s:
        v = s.get(Variant, vid)
        p = v.product
        _log(s, actor, f"حذف مقاس {v.size} ({v.color}) من {p.name}")
        s.delete(v)
        s.flush()
        _archive_if_empty(s, actor, p)


def delete_product(actor, pid):
    with session_scope() as s:
        _require_admin(s, actor)
        p = s.get(Product, pid)
        p.active = False
        _log(s, actor, f"حذف موديل: {p.name}")


def low_stock():
    with session_scope() as s:
        rows = (s.query(Product.name, Variant.color, Variant.size, Variant.qty)
                .join(Variant).filter(Product.active.is_(True), Variant.qty <= LOW_STOCK)
                .order_by(Variant.qty, Product.name).all())
        return [dict(name=r[0], color=r[1], size=r[2], qty=r[3]) for r in rows]


# ---------------------------------------------------------- customer loyalty
def _clean_wa(whatsapp):
    return re.sub(r"[\s\-+()]", "", whatsapp or "")


def get_customer_loyalty(whatsapp):
    wa = _clean_wa(whatsapp)
    if not wa:
        return dict(whatsapp="", name="", points=0, can_redeem=False)
    with session_scope() as s:
        c = s.query(CustomerLoyalty).filter_by(whatsapp=wa).first()
        pts = c.points if c else 0
        return dict(whatsapp=wa, name=(c.name or "") if c else "", points=pts,
                    can_redeem=pts >= LOYALTY_REDEEM_POINTS)


def loyalty_whatsapp_message(name, points, redeemed=False, discount_amount=0.0):
    hello = f"أهلاً بحضرتك يا {name}" if name and name != "-" else "أهلاً بحضرتك"
    if redeemed:
        return (
            f"{hello} في *Shouezy* 👠🎉\n"
            f"تم تطبيق *خصم الولاء 20%* ({discount_amount:,.2f} ج.م) على فاتورتك باستخدام 100 نقطة!\n"
            f"رصيد نقاطك المتبقي الآن: *{points} نقطة*.\n"
            "كل منتج تشتريه يضيف لك 10 نقاط جديدة — نورتنا دائماً! 🌸"
        )
    if points >= LOYALTY_REDEEM_POINTS:
        return (
            f"{hello} في *Shouezy* 👠🎁\n"
            f"مبروك! رصيد نقاطك وصل إلى *{points} نقطة* 🌟\n"
            "أنت الآن مؤهل للحصول على *خصم 20%* فوري في زيارتك القادمة للمحل (بخصم 100 نقطة).\n"
            "نتشرف بزيارتك لاستلام الخصم في أي وقت! 🌸"
        )
    rem = max(0, LOYALTY_REDEEM_POINTS - points)
    return (
        f"{hello} في *Shouezy* 👠\n"
        f"رصيد نقاطك الحالي: *{points} نقطة* (كل منتج = 10 نقاط).\n"
        f"متبقي لك *{rem} نقطة* فقط للحصول على *خصم 20%*! 🌸"
    )


# ------------------------------------------------------------------- sales
def create_sale(uid, items, discount, shipping, payment, cname, whatsapp, paid_amount=None,
                use_loyalty_discount=False):
    """items: list of (product_id, color, size, qty)."""
    if not items:
        raise ServiceError("الفاتورة فارغة")
    if payment not in PAYMENTS:
        raise ServiceError("اختر طريقة دفع صحيحة")
    discount, shipping = _num(discount, "الخصم"), _num(shipping, "الشحن")
    wa = _clean_wa(whatsapp)
    if wa and not re.fullmatch(r"\d{8,15}", wa):
        raise ServiceError("رقم الواتساب غير صالح")
    need = {}
    for pid, color, size, qty in items:
        if int(qty) <= 0:
            raise ServiceError("الكمية يجب أن تكون أكبر من صفر")
        need[(pid, color, size)] = need.get((pid, color, size), 0) + int(qty)
    with session_scope() as s:
        inv = Invoice(number=uuid.uuid4().hex[:12], date=datetime.now(), user_id=uid,
                      customer_name=(cname or "").strip(), whatsapp=wa, payment=payment)
        lines, subtotal, cost, touched = [], 0.0, 0.0, set()
        for (pid, color, size), qty in need.items():
            p = s.get(Product, pid)
            v = s.query(Variant).filter_by(product_id=pid, color=color, size=size).first()
            if not p or not p.active or not v:
                raise ServiceError("الصنف المطلوب غير متوفر")
            if v.qty < qty:
                raise ServiceError(f"المتاح من {p.name} ({color} - {size}) هو {v.qty} فقط")
            v.qty -= qty
            if v.qty <= 0:
                s.delete(v)
            touched.add(p)
            lines.append(InvoiceItem(product_id=pid, product_name=p.name, color=color, size=size,
                                     qty=qty, price=p.selling_price, cost=p.purchase_price))
            subtotal += p.selling_price * qty
            cost += p.purchase_price * qty
        loyalty_disc = 0.0
        cust = s.query(CustomerLoyalty).filter_by(whatsapp=wa).first() if wa else None
        if use_loyalty_discount:
            if not wa:
                raise ServiceError("أدخل رقم واتساب العميل لتطبيق خصم النقاط")
            if not cust or cust.points < LOYALTY_REDEEM_POINTS:
                raise ServiceError(f"نقاط العميل غير كافية (المطلوب {LOYALTY_REDEEM_POINTS} نقطة)")
            loyalty_disc = round(subtotal * LOYALTY_DISCOUNT_PCT, 2)
            cust.points -= LOYALTY_REDEEM_POINTS
            discount = min(subtotal, round(discount + loyalty_disc, 2))
        if discount > subtotal:
            raise ServiceError("الخصم أكبر من إجمالي الفاتورة")
        inv.subtotal, inv.discount, inv.shipping, inv.cost = subtotal, discount, shipping, cost
        inv.total = subtotal - discount + shipping
        if payment == "آجل / جزء منه":
            paid = _num(0 if paid_amount is None else paid_amount, "المبلغ المدفوع")
            if paid > inv.total:
                raise ServiceError("المبلغ المدفوع أكبر من إجمالي الفاتورة")
        else:
            paid = inv.total
        inv.paid_amount = paid
        s.add(inv)
        s.flush()
        inv.number = f"INV-{inv.id:05d}"
        for ln in lines:
            ln.invoice_id = inv.id
            s.add(ln)
        earned = sum(need.values()) * LOYALTY_POINTS_PER_ITEM
        if wa:
            if not cust:
                cust = CustomerLoyalty(whatsapp=wa, name=(cname or "").strip(), points=0)
                s.add(cust)
            elif (cname or "").strip():
                cust.name = cname.strip()
            cust.points += earned
            cust.updated_at = datetime.now()
            _log(s, uid, f"نقاط عميل {cust.name or wa}: +{earned} (الرصيد {cust.points})")
        _log(s, uid, f"بيع فاتورة {inv.number} بإجمالي {inv.total:,.2f}")
        for p in touched:
            _archive_if_empty(s, uid, p)
        return inv.id


def _inv_dict(i, full=False):
    sold = sum(x.qty for x in i.items)
    ret = sum(x.returned_qty for x in i.items)
    status = "مكتملة" if ret == 0 else ("مرتجعة بالكامل" if ret >= sold else "مرتجع جزئي")
    paid = i.paid_amount if i.paid_amount is not None else i.total
    remaining = max(0.0, round(i.total - paid, 2))
    d = dict(id=i.id, number=i.number, date=i.date, seller=i.user.name if i.user else "-",
             customer=i.customer_name or "-", whatsapp=i.whatsapp or "", payment=i.payment,
             subtotal=i.subtotal, discount=i.discount, shipping=i.shipping, total=i.total,
             paid=paid, remaining=remaining, status=status)
    if full:
        d["items"] = [dict(id=x.id, name=x.product_name, color=x.color, size=x.size, qty=x.qty,
                           returned=x.returned_qty, price=x.price) for x in i.items]
    return d


def list_invoices(search="", user_id=None, period="all"):
    with session_scope() as s:
        q = s.query(Invoice).options(selectinload(Invoice.items), joinedload(Invoice.user))
        if search.strip():
            t = f"%{search.strip()}%"
            q = q.filter((Invoice.number.like(t)) | (Invoice.customer_name.like(t)) | (Invoice.whatsapp.like(t)))
        if user_id:
            q = q.filter(Invoice.user_id == user_id)
        today = date.today()
        if period == "today":
            q = q.filter(Invoice.date >= datetime.combine(today, time.min))
        elif period == "14days":
            q = q.filter(Invoice.date >= datetime.combine(today - timedelta(days=14), time.min))
        elif period == "month":
            q = q.filter(Invoice.date >= datetime.combine(today.replace(day=1), time.min))
        return [d for d in (_inv_dict(i) for i in q.order_by(Invoice.id.desc()).limit(1000).all())
                if d["status"] != "مرتجعة بالكامل"]


def get_invoice(iid):
    with session_scope() as s:
        i = (s.query(Invoice).options(selectinload(Invoice.items), joinedload(Invoice.user))
             .filter_by(id=iid).first())
        if not i:
            raise ServiceError("الفاتورة غير موجودة")
        d = _inv_dict(i, full=True)
        if i.whatsapp:
            c = s.query(CustomerLoyalty).filter_by(whatsapp=i.whatsapp).first()
            d["loyalty_points"] = c.points if c else 0
        else:
            d["loyalty_points"] = 0
        return d


def mark_invoice_whatsapp_sent(iid, now=None):
    with session_scope() as s:
        i = s.get(Invoice, iid)
        if i and not i.wa_sent_at:
            i.wa_sent_at = now or datetime.now()


def due_followups(hours=12, now=None):
    cutoff = (now or datetime.now()) - timedelta(hours=hours)
    with session_scope() as s:
        rows = (s.query(Invoice).options(selectinload(Invoice.items), joinedload(Invoice.user))
                .filter(Invoice.wa_sent_at.isnot(None), Invoice.followup_sent_at.is_(None),
                        Invoice.wa_sent_at <= cutoff, Invoice.whatsapp != "", Invoice.whatsapp.isnot(None))
                .order_by(Invoice.wa_sent_at.asc()).all())
        out = []
        for i in rows:
            d = _inv_dict(i, full=True)
            d["wa_sent_at"] = i.wa_sent_at
            out.append(d)
        return out


def mark_followup_sent(uid, iid, now=None):
    with session_scope() as s:
        i = s.get(Invoice, iid)
        if i and not i.followup_sent_at:
            i.followup_sent_at = now or datetime.now()
            _log(s, uid, f"إرسال متابعة رضا العميل لفاتورة {i.number} ({i.customer_name or i.whatsapp})")


def followup_whatsapp_message(inv):
    cname = inv.get("customer")
    hello = f"أهلاً بحضرتك يا {cname}" if cname and cname != "-" else "أهلاً بحضرتك"
    return (
        f"{hello} في *Shouezy* 👠\n"
        f"حابين نطمن على طلب حضرتك (فاتورة رقم *{inv['number']}*):\n"
        "1️⃣ هل المنتج عجب حضرتك والمقاس والخامة مناسبين؟\n"
        "2️⃣ هل في أي ملحوظات أو حاجة نقدر نحسنها لراحتك؟\n"
        "3️⃣ لو في أي موديل أو مقاس أو حاجة حابب نزودهالك في الطلبات الجاية بلغنا فوراً ونسعد بخدمتك دائماً! 🌸"
    )


def send_whatsapp_api(phone, message):
    """Send WhatsApp text message silently via Meta WhatsApp Cloud API if configured.
    Returns True if sent via API, False if Cloud API credentials are not configured.
    """
    phone_id = (get_setting("wa_phone_id") or "").strip()
    token = (get_setting("wa_token") or "").strip()
    if not phone_id or not token:
        return False
    p = re.sub(r"[\s\-+()]", "", phone or "")
    if p.startswith("01") and len(p) == 11:
        p = "2" + p
    if not p:
        raise ServiceError("رقم الواتساب غير صالح")
    url = f"https://graph.facebook.com/v20.0/{phone_id}/messages"
    payload = json.dumps({
        "messaging_product": "whatsapp",
        "to": p,
        "type": "text",
        "text": {"body": message},
    }).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status >= 400:
                raise ServiceError(f"فشل إرسال واتساب التلقائي (HTTP {resp.status})")
        return True
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")
        logging.error("WhatsApp Cloud API error: %s", detail)
        raise ServiceError(f"فشل إرسال واتساب التلقائي ({e.code})")
    except Exception as e:
        logging.exception("WhatsApp Cloud API request failed")
        raise ServiceError(f"تعذر الاتصال بخدمة واتساب: {e}")


def process_auto_followups(uid, hours=12):
    """Automatically send 12h follow-ups in the background when Cloud API is configured."""
    if not ((get_setting("wa_phone_id") or "").strip() and (get_setting("wa_token") or "").strip()):
        return 0
    sent = 0
    for inv in due_followups(hours):
        try:
            if send_whatsapp_api(inv["whatsapp"], followup_whatsapp_message(inv)):
                mark_followup_sent(uid, inv["id"])
                sent += 1
        except ServiceError:
            logging.exception("Auto follow-up failed for %s", inv["number"])
    return sent


# ----------------------------------------------------------------- returns
def _do_return(s, uid, inv, item, qty):
    avail = item.qty - item.returned_qty
    if qty <= 0 or qty > avail:
        raise ServiceError(f"الكمية المتاحة للإرجاع {avail} فقط")
    ratio = (1 - inv.discount / inv.subtotal) if inv.subtotal else 1
    amount = round(item.price * qty * ratio, 2)
    profit = round(amount - item.cost * qty, 2)
    item.returned_qty += qty
    v = s.query(Variant).filter_by(product_id=item.product_id, color=item.color, size=item.size).first()
    if v:
        v.qty += qty
    else:
        s.add(Variant(product_id=item.product_id, color=item.color, size=item.size, qty=qty))
    p = s.get(Product, item.product_id)
    if p and not p.active:
        p.active = True
    s.add(ReturnRec(date=datetime.now(), invoice_id=inv.id, item_id=item.id, qty=qty,
                    amount=amount, profit=profit, user_id=uid))
    return amount


def return_item(uid, item_id, qty):
    with session_scope() as s:
        item = s.get(InvoiceItem, item_id)
        inv = s.get(Invoice, item.invoice_id)
        amount = _do_return(s, uid, inv, item, int(qty))
        _log(s, uid, f"مرتجع {int(qty)} × {item.product_name} من {inv.number} بقيمة {amount:,.2f}")
        return amount


def return_invoice(uid, invoice_id):
    with session_scope() as s:
        inv = s.query(Invoice).options(selectinload(Invoice.items)).filter_by(id=invoice_id).first()
        total, any_ = 0.0, False
        for it in inv.items:
            if it.qty - it.returned_qty > 0:
                total += _do_return(s, uid, inv, it, it.qty - it.returned_qty)
                any_ = True
        if not any_:
            raise ServiceError("تم إرجاع هذه الفاتورة بالكامل من قبل")
        _log(s, uid, f"مرتجع فاتورة كاملة {inv.number} بقيمة {total:,.2f}")
        return total


# ---------------------------------------------------------------- expenses
def add_expense(uid, category, amount, day, note=""):
    if category not in EXPENSE_CATS:
        raise ServiceError("اختر تصنيف المصروف")
    amount = _num(amount, "المبلغ")
    if amount <= 0:
        raise ServiceError("المبلغ يجب أن يكون أكبر من صفر")
    with session_scope() as s:
        _require_admin(s, uid)
        s.add(Expense(category=category, amount=amount, date=day, note=(note or "").strip(), user_id=uid))
        _log(s, uid, f"تسجيل مصروف {category} بمبلغ {amount:,.2f}")


def list_expenses(start=None, end=None):
    with session_scope() as s:
        q = s.query(Expense).options(joinedload(Expense.user))
        if start:
            q = q.filter(Expense.date >= start)
        if end:
            q = q.filter(Expense.date <= end)
        return [dict(id=e.id, category=e.category, amount=e.amount, date=e.date, note=e.note or "",
                     user=e.user.name if e.user else "-") for e in q.order_by(Expense.date.desc(), Expense.id.desc())]


def delete_expense(uid, eid):
    with session_scope() as s:
        _require_admin(s, uid)
        e = s.get(Expense, eid)
        _log(s, uid, f"حذف مصروف {e.category} بمبلغ {e.amount:,.2f}")
        s.delete(e)


def purge_old_expenses(uid, months=3):
    today = date.today()
    m = today.month - months
    y = today.year + (m - 1) // 12
    m = (m - 1) % 12 + 1
    cutoff = date(y, m, min(today.day, calendar.monthrange(y, m)[1]))
    with session_scope() as s:
        _require_admin(s, uid)
        deleted = s.query(Expense).filter(Expense.date < cutoff).delete(synchronize_session=False)
        _log(s, uid, f"مسح {deleted} مصروف أقدم من {months} شهور")
        return deleted


def get_rent_schedule():
    day = get_setting("rent_day")
    amt = get_setting("rent_amount")
    return (int(day), float(amt or 0)) if day else (None, 0.0)


def set_rent_schedule(uid, day, amount):
    day = int(day)
    if not 1 <= day <= 31:
        raise ServiceError("يوم الدفع يجب أن يكون بين 1 و 31")
    amount = _num(amount, "مبلغ الإيجار")
    with session_scope() as s:
        _require_admin(s, uid)
        _log(s, uid, f"تحديد معاد الإيجار الشهري: يوم {day} بمبلغ {amount:,.2f}")
    set_setting("rent_day", str(day))
    set_setting("rent_amount", str(amount))


def rent_reminder(today=None):
    day, amount = get_rent_schedule()
    if not day:
        return None
    today = today or date.today()
    due = date(today.year, today.month, min(day, calendar.monthrange(today.year, today.month)[1]))
    if due < today:
        ny, nm = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        due = date(ny, nm, min(day, calendar.monthrange(ny, nm)[1]))
    return dict(days_left=(due - today).days, due=due, amount=amount)


# -------------------------------------------------------- daily deductions
def add_daily_deduction(uid, amount, purpose, day=None, note=""):
    purpose = (purpose or "").strip()
    if not purpose:
        raise ServiceError("أدخل غرض الخصم (مثال: إيجار / كهرباء / جمعية)")
    amount = _num(amount, "المبلغ")
    if amount <= 0:
        raise ServiceError("المبلغ يجب أن يكون أكبر من صفر")
    day = day or date.today()
    with session_scope() as s:
        _require_admin(s, uid)
        s.add(DailyDeduction(date=day, amount=amount, purpose=purpose, note=(note or "").strip(), user_id=uid))
        _log(s, uid, f"خصم يومي من الربح ({day:%Y-%m-%d}): {amount:,.2f} ج.م لغرض {purpose}")


def list_daily_deductions(start=None, end=None):
    with session_scope() as s:
        q = s.query(DailyDeduction).options(joinedload(DailyDeduction.user))
        if start:
            q = q.filter(DailyDeduction.date >= start)
        if end:
            q = q.filter(DailyDeduction.date <= end)
        rows = q.order_by(DailyDeduction.date.desc(), DailyDeduction.id.desc()).all()
        return [dict(id=d.id, date=d.date, amount=d.amount, purpose=d.purpose, note=d.note or "",
                     user=d.user.name if d.user else "-") for d in rows]


def delete_daily_deduction(uid, did):
    with session_scope() as s:
        _require_admin(s, uid)
        d = s.get(DailyDeduction, did)
        _log(s, uid, f"حذف خصم يومي ({d.date:%Y-%m-%d}): {d.amount:,.2f} - {d.purpose}")
        s.delete(d)


def needs_daily_deduction_alert(now=None):
    now = now or datetime.now()
    if now.hour < 22:
        return False
    with session_scope() as s:
        return s.query(DailyDeduction).filter(DailyDeduction.date == now.date()).count() == 0


# ----------------------------------------------------------------- reports
def period_report(start, end):
    a, b = datetime.combine(start, time.min), datetime.combine(end, time.max)
    with session_scope() as s:
        invs = (s.query(Invoice).options(selectinload(Invoice.items), joinedload(Invoice.user))
                .filter(Invoice.date.between(a, b)).all())
        rets = s.query(ReturnRec).filter(ReturnRec.date.between(a, b)).all()
        exps = s.query(Expense).filter(Expense.date.between(start, end)).all()
        deds = s.query(DailyDeduction).filter(DailyDeduction.date.between(start, end)).all()
        by_emp, by_cat = {}, {}
        for i in invs:
            r = by_emp.setdefault(i.user.name if i.user else "-", [0, 0.0])
            r[0] += 1
            r[1] += (i.subtotal - i.discount)
        for e in exps:
            by_cat[e.category] = by_cat.get(e.category, 0) + e.amount
        for d in deds:
            key = f"خصم يومي: {d.purpose}"
            by_cat[key] = by_cat.get(key, 0) + d.amount
        daily_deductions = sum(d.amount for d in deds)
        sales = sum(i.subtotal - i.discount for i in invs)
        shipping = sum(i.shipping for i in invs)
        returns = sum(r.amount for r in rets)
        cogs = max(0.0, round(sum(i.cost for i in invs) - sum(r.amount - r.profit for r in rets), 2))
        gross = sum(i.subtotal - i.discount - i.cost for i in invs) - sum(r.profit for r in rets)
        expenses = sum(e.amount for e in exps) + daily_deductions
        return dict(sales=sales, shipping=shipping, returns=returns, net_sales=max(0.0, sales - returns), cogs=cogs,
                    gross_profit=round(gross, 2), expenses=expenses, daily_deductions=daily_deductions,
                    net_profit=round(gross - expenses, 2),
                    items_sold=max(0, sum(x.qty for i in invs for x in i.items) - sum(r.qty for r in rets)),
                    invoices=len(invs), by_emp=sorted(by_emp.items(), key=lambda kv: -kv[1][1]),
                    by_cat=sorted(by_cat.items(), key=lambda kv: -kv[1]))


# ----------------------------------------------------------- merchant debts
def list_merchant_debts(include_settled=False):
    with session_scope() as s:
        q = s.query(MerchantDebt).options(
            joinedload(MerchantDebt.user),
            selectinload(MerchantDebt.payments).joinedload(MerchantDebtPayment.user),
        )
        if not include_settled:
            q = q.filter(MerchantDebt.active.is_(True))
        rows = q.order_by(MerchantDebt.due_date.asc(), MerchantDebt.id.desc()).all()
        out = []
        for d in rows:
            rem = max(0.0, round(d.total_debt - d.paid_amount, 2))
            pays = [dict(id=p.id, kind=p.kind, amount=p.amount, date=p.date, note=p.note or "",
                         user=p.user.name if p.user else "-") for p in d.payments]
            out.append(dict(id=d.id, merchant=d.merchant_name, phone=d.phone or "",
                            total=d.total_debt, paid=d.paid_amount, remaining=rem,
                            date=d.date, due_date=d.due_date, note=d.note or "",
                            active=d.active, user=d.user.name if d.user else "-", payments=pays))
        return out


def add_merchant_debt(uid, merchant_name, total_debt, paid_amount=0, day=None, note="", phone="", due_date=None):
    name = (merchant_name or "").strip()
    if not name:
        raise ServiceError("اسم التاجر / المصنع مطلوب")
    total_debt = _num(total_debt, "المبلغ الأصلي")
    paid_amount = _num(paid_amount, "المدفوع")
    if total_debt <= 0:
        raise ServiceError("المبلغ الأصلي يجب أن يكون أكبر من صفر")
    if paid_amount > total_debt:
        raise ServiceError("المدفوع أكبر من المبلغ الأصلي")
    ph = re.sub(r"[\s\-+()]", "", phone or "")
    if ph and not re.fullmatch(r"\d{8,15}", ph):
        raise ServiceError("رقم التليفون غير صالح")
    day = day or date.today()
    with session_scope() as s:
        _require_admin(s, uid)
        d = MerchantDebt(merchant_name=name, phone=ph, total_debt=total_debt, paid_amount=paid_amount,
                         date=day, due_date=due_date, note=(note or "").strip(),
                         active=(total_debt - paid_amount) > 0.005, user_id=uid)
        s.add(d)
        s.flush()
        if paid_amount > 0:
            s.add(MerchantDebtPayment(debt_id=d.id, merchant_name=name, kind="payment",
                                      amount=paid_amount, note="دفعة مقدمة", user_id=uid))
        _log(s, uid, f"تسجيل دين تاجر {name}: {total_debt:,.2f} (مدفوع {paid_amount:,.2f})")
        return d.id


def pay_merchant_debt(uid, did, amount, note=""):
    amount = _num(amount, "المبلغ المدفوع")
    if amount <= 0:
        raise ServiceError("المبلغ يجب أن يكون أكبر من صفر")
    with session_scope() as s:
        _require_admin(s, uid)
        d = s.get(MerchantDebt, did)
        rem = max(0.0, round(d.total_debt - d.paid_amount, 2))
        if amount > rem:
            raise ServiceError(f"المتبقي لهذا التاجر {rem:,.2f} فقط")
        d.paid_amount = round(d.paid_amount + amount, 2)
        new_rem = max(0.0, round(d.total_debt - d.paid_amount, 2))
        s.add(MerchantDebtPayment(debt_id=d.id, merchant_name=d.merchant_name, kind="payment",
                                  amount=amount, note=(note or "").strip(), user_id=uid))
        finished = new_rem <= 0.005
        if finished:
            d.active = False
            _log(s, uid, f"سداد كامل دين {d.merchant_name} ({amount:,.2f})")
        else:
            _log(s, uid, f"سداد دفعة لتاجر {d.merchant_name}: {amount:,.2f}")
        return dict(finished=finished, merchant=d.merchant_name, remaining=new_rem)


def increase_merchant_debt(uid, did, amount, note="", due_date=None):
    amount = _num(amount, "المبلغ المضاف")
    if amount <= 0:
        raise ServiceError("المبلغ يجب أن يكون أكبر من صفر")
    with session_scope() as s:
        _require_admin(s, uid)
        d = s.get(MerchantDebt, did)
        d.total_debt = round(d.total_debt + amount, 2)
        d.active = True
        if due_date:
            d.due_date = due_date
        s.add(MerchantDebtPayment(debt_id=d.id, merchant_name=d.merchant_name, kind="increase",
                                  amount=amount, note=(note or "").strip(), user_id=uid))
        _log(s, uid, f"زيادة دين تاجر {d.merchant_name} بمبلغ {amount:,.2f}")


def list_merchant_payments(limit=500):
    with session_scope() as s:
        rows = (s.query(MerchantDebtPayment).options(joinedload(MerchantDebtPayment.user))
                .order_by(MerchantDebtPayment.date.desc(), MerchantDebtPayment.id.desc()).limit(limit).all())
        return [dict(id=p.id, merchant=p.merchant_name, kind=p.kind, amount=p.amount,
                     date=p.date, note=p.note or "", user=p.user.name if p.user else "-") for p in rows]


def delete_merchant_debt(uid, did):
    with session_scope() as s:
        _require_admin(s, uid)
        d = s.get(MerchantDebt, did)
        _log(s, uid, f"حذف دين تاجر {d.merchant_name}")
        s.query(MerchantDebtPayment).filter_by(debt_id=did).delete(synchronize_session=False)
        s.delete(d)


def debts_summary():
    with session_scope() as s:
        invs = s.query(Invoice).all()
        receivables = round(sum(max(0.0, i.total - (i.paid_amount if i.paid_amount is not None else i.total)) for i in invs), 2)
        debts = s.query(MerchantDebt).filter(MerchantDebt.active.is_(True)).all()
        payables = round(sum(max(0.0, d.total_debt - d.paid_amount) for d in debts), 2)
        return dict(receivables=receivables, payables=payables, net=round(receivables - payables, 2))


def daily_whatsapp_report(today=None):
    today = today or date.today()
    rep = period_report(today, today)
    debts = debts_summary()
    lines = [
        f"📊 *تقرير Shouezy اليومي — {today.strftime('%Y-%m-%d')}*",
        f"🧾 عدد الفواتير: {rep['invoices']} | القطع المباعة: {rep['items_sold']}",
        f"💰 إجمالي المبيعات (بدون الشحن): {rep['sales']:,.2f} ج.م",
        f"🚚 الشحن: {rep['shipping']:,.2f} ج.م",
        f"↩️ المرتجعات: {rep['returns']:,.2f} ج.م",
        f"✅ صافي المبيعات: {rep['net_sales']:,.2f} ج.م",
        f"📦 تكلفة البضاعة: {rep['cogs']:,.2f} ج.م",
        f"💸 المصروفات (شاملة الإيجار اليومي): {rep['expenses']:,.2f} ج.م",
        f"📈 *صافي الربح: {rep['net_profit']:,.2f} ج.م*",
        "",
        f"🟢 ليك عند العملاء (آجل): {debts['receivables']:,.2f} ج.م",
        f"🔴 عليك للتجار (ديون): {debts['payables']:,.2f} ج.م",
    ]
    return "\n".join(lines)


def list_activity(user_id=None, limit=1000):
    with session_scope() as s:
        q = s.query(Activity, User.name).outerjoin(User, Activity.user_id == User.id)
        if user_id:
            q = q.filter(Activity.user_id == user_id)
        return [dict(date=a.date, user=n or "-", action=a.action)
                for a, n in q.order_by(Activity.id.desc()).limit(limit).all()]


# ----------------------------------------------------------- excel / backup
def export_excel(path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    wb.remove(wb.active)

    def sheet(title, headers, rows):
        ws = wb.create_sheet(title)
        ws.sheet_view.rightToLeft = True
        ws.append(headers)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="FF2E63")
            c.alignment = Alignment(horizontal="center")
        for r in rows:
            ws.append(list(r))
        for col in ws.columns:
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max(12, width + 3), 45)

    with session_scope() as s:
        prods = s.query(Product).options(selectinload(Product.variants)).filter_by(active=True).all()
        sheet("المنتجات", ["الموديل", "سعر الشراء", "سعر البيع", "إجمالي الكمية"],
              [(p.name, p.purchase_price, p.selling_price, sum(v.qty for v in p.variants)) for p in prods])
        sheet("المخزون", ["الموديل", "اللون", "المقاس", "الكمية"],
              [(p.name, v.color, v.size, v.qty) for p in prods for v in p.variants])
        invs = (s.query(Invoice).options(selectinload(Invoice.items), joinedload(Invoice.user))
                .order_by(Invoice.id).all())
        sheet("الفواتير", ["رقم الفاتورة", "التاريخ", "البائع", "العميل", "واتساب", "الدفع", "الإجمالي الفرعي",
                           "الخصم", "الشحن", "الإجمالي", "المدفوع", "المتبقي", "الحالة"],
              [(d["number"], d["date"].strftime("%Y-%m-%d %H:%M"), d["seller"], d["customer"], d["whatsapp"],
                d["payment"], d["subtotal"], d["discount"], d["shipping"], d["total"], d["paid"], d["remaining"], d["status"])
               for d in (_inv_dict(i) for i in invs)])
        sheet("تفاصيل الفواتير", ["رقم الفاتورة", "الموديل", "اللون", "المقاس", "الكمية", "السعر", "المرتجع"],
              [(i.number, x.product_name, x.color, x.size, x.qty, x.price, x.returned_qty)
               for i in invs for x in i.items])
        inv_map = {i.id: i.number for i in invs}
        rets = s.query(ReturnRec).options(joinedload(ReturnRec.user)).order_by(ReturnRec.id).all()
        sheet("المرتجعات", ["التاريخ", "رقم الفاتورة", "الكمية", "المبلغ", "الربح المخصوم", "الموظف"],
              [(r.date.strftime("%Y-%m-%d %H:%M"), inv_map.get(r.invoice_id, "-"), r.qty, r.amount,
                r.profit, r.user.name if r.user else "-") for r in rets])
        exps = s.query(Expense).options(joinedload(Expense.user)).order_by(Expense.date).all()
        sheet("المصروفات", ["التصنيف", "المبلغ", "التاريخ", "ملاحظة", "الموظف"],
              [(e.category, e.amount, e.date.strftime("%Y-%m-%d"), e.note, e.user.name if e.user else "-")
               for e in exps])
        deds = s.query(DailyDeduction).options(joinedload(DailyDeduction.user)).order_by(DailyDeduction.date).all()
        sheet("الخصومات اليومية", ["التاريخ", "المبلغ المخصوم", "الغرض", "ملاحظة", "المدير"],
              [(d.date.strftime("%Y-%m-%d"), d.amount, d.purpose, d.note or "", d.user.name if d.user else "-")
               for d in deds])
        mdebts = s.query(MerchantDebt).options(joinedload(MerchantDebt.user)).order_by(MerchantDebt.date).all()
        sheet("ديون التجار", ["التاجر", "إجمالي الدين", "المدفوع", "المتبقي", "التاريخ", "ملاحظة", "المسؤول"],
              [(d.merchant_name, d.total_debt, d.paid_amount, max(0.0, round(d.total_debt - d.paid_amount, 2)),
                d.date.strftime("%Y-%m-%d"), d.note or "", d.user.name if d.user else "-") for d in mdebts])
    first_day = min([i.date.date() for i in invs] + [e.date for e in exps] + [d.date for d in deds],
                    default=date.today())
    rep = period_report(first_day, date.today())
    debts = debts_summary()
    sheet("ملخص التقارير", ["البند", "القيمة"],
          [("إجمالي المبيعات (بدون الشحن)", rep["sales"]), ("الشحن", rep["shipping"]),
           ("المرتجعات", rep["returns"]), ("صافي المبيعات", rep["net_sales"]),
           ("تكلفة البضاعة", rep["cogs"]), ("إجمالي الربح", rep["gross_profit"]), ("المصروفات", rep["expenses"]),
           ("صافي الربح", rep["net_profit"]), ("ليك عند العملاء (آجل)", debts["receivables"]),
           ("عليك للتجار (ديون)", debts["payables"])]
          + [(f"مبيعات {n}", v[1]) for n, v in rep["by_emp"]])
    wb.save(path)


def backup_db(dst):
    src, out = sqlite3.connect(DB_PATH), sqlite3.connect(dst)
    try:
        src.backup(out)
    finally:
        out.close()
        src.close()


DEFAULT_GDRIVE_EMAIL = "aboelbnadek@gmail.com"
GDRIVE_CREDS_PATH = DATA / "gdrive_credentials.json"
GDRIVE_TOKEN_PATH = DATA / "gdrive_token.json"


def _is_dir_writable(path):
    """Verify a directory exists and accepts new files (handles virtual drives like G:)."""
    p = Path(path)
    if not p.exists() or not p.is_dir():
        return False
    probe = p / f".shouezy_probe_{uuid.uuid4().hex[:8]}"
    try:
        probe.write_bytes(b"ok")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        try:
            probe.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def get_gdrive_sync_dir():
    """Return configured or auto-detected Google Drive for Desktop sync folder."""
    custom = (get_setting("gdrive_dir") or "").strip()
    if custom:
        p = Path(custom)
        if p.exists() and p.is_dir():
            return p
    home = Path.home()
    candidates = [home / "Google Drive", home / "My Drive"] + [
        Path(f"{d}:/My Drive") for d in string.ascii_uppercase
    ] + [
        Path(f"{d}:/Google Drive") for d in string.ascii_uppercase
    ]
    for c in candidates:
        if c.exists() and c.is_dir():
            return c / "Shouezy_Backups"
    return None


def needs_gdrive_setup():
    """Return True when this device has no valid writable Google Drive backup folder or API credentials."""
    if GDRIVE_CREDS_PATH.exists():
        return False
    custom = (get_setting("gdrive_dir") or "").strip()
    if not custom:
        return True
    return not _is_dir_writable(custom)


def set_gdrive_sync_dir(path):
    """Validate and persist the Google Drive backup folder for this device."""
    raw = (path or "").strip()
    if not raw:
        raise ServiceError("اختر مجلد Google Drive أولاً")
    p = Path(raw)
    try:
        p.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise ServiceError(f"تعذر إنشاء أو فتح المجلد:\n{p}\n{e}")
    if not _is_dir_writable(p):
        raise ServiceError(
            f"المجلد غير قابل للكتابة:\n{p}\n"
            "تأكد من تشغيل Google Drive for Desktop وتسجيل الدخول، أو اختر مجلداً آخر."
        )
    set_setting("gdrive_dir", str(p))
    set_setting("gdrive_email", DEFAULT_GDRIVE_EMAIL)
    return str(p)


def set_gdrive_credentials(src):
    if not src or not Path(src).exists():
        raise ServiceError("ملف credentials.json غير موجود")
    shutil.copyfile(src, GDRIVE_CREDS_PATH)
    set_setting("gdrive_email", DEFAULT_GDRIVE_EMAIL)
    return str(GDRIVE_CREDS_PATH)


def _safe_copy_to_drive(src_file, dst_file):
    """Copy a SQLite backup safely to normal or virtual drives (avoids Errno 22 from shutil.copyfile)."""
    src_file = Path(src_file)
    dst_file = Path(dst_file)
    dst_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst_file.with_suffix(dst_file.suffix + ".tmp")
    data = src_file.read_bytes()
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
        os.replace(tmp, dst_file)
        return
    except OSError:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
    # Fallback: write directly via SQLite backup API or raw bytes
    try:
        with open(dst_file, "wb") as f:
            f.write(data)
            f.flush()
        return
    except OSError:
        pass
    shutil.copy2(src_file, dst_file)


def upload_backup_to_gdrive(db_file, keep=20, raise_on_error=False):
    """Upload backup to Google Drive via API (if configured) or copy to Drive sync folder."""
    db_file = Path(db_file)
    if not db_file.exists():
        return None
    # 1) Direct Google Drive API v3 upload (requires credentials.json + google-api-python-client)
    if GDRIVE_CREDS_PATH.exists():
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
            from googleapiclient.http import MediaFileUpload

            scopes = ["https://www.googleapis.com/auth/drive.file"]
            creds = None
            if GDRIVE_TOKEN_PATH.exists():
                creds = Credentials.from_authorized_user_file(str(GDRIVE_TOKEN_PATH), scopes)
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(str(GDRIVE_CREDS_PATH), scopes)
                    creds = flow.run_local_server(port=0)
                GDRIVE_TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

            svc = build("drive", "v3", credentials=creds)
            folder_q = "name='Shouezy_Backups' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            res = svc.files().list(q=folder_q, fields="files(id)").execute().get("files", [])
            if res:
                folder_id = res[0]["id"]
            else:
                meta = {"name": "Shouezy_Backups", "mimeType": "application/vnd.google-apps.folder"}
                folder_id = svc.files().create(body=meta, fields="id").execute()["id"]

            fmeta = {"name": db_file.name, "parents": [folder_id]}
            media = MediaFileUpload(str(db_file), mimetype="application/x-sqlite3", resumable=False)
            svc.files().create(body=fmeta, media_body=media, fields="id").execute()
            return "api"
        except Exception as e:
            logging.exception("Google Drive API backup upload failed")
            if raise_on_error:
                raise ServiceError(f"فشل رفع النسخة عبر Google Drive API:\n{e}")

    # 2) Google Drive for Desktop sync folder fallback
    gdir = get_gdrive_sync_dir()
    if gdir:
        try:
            gdir.mkdir(parents=True, exist_ok=True)
            dst = gdir / db_file.name
            _safe_copy_to_drive(db_file, dst)
            old = sorted(gdir.glob("auto_*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
            for p in old[keep:]:
                p.unlink(missing_ok=True)
            return str(dst)
        except Exception as e:
            logging.exception("Google Drive sync folder backup failed")
            if raise_on_error:
                raise ServiceError(
                    f"تعذر حفظ النسخة في مجلد Google Drive:\n{gdir}\nالسبب: {e}\n"
                    "تأكد من تشغيل Google Drive for Desktop أو اختر مجلداً آخر."
                )
    return None


def auto_backup(keep=20):
    """Silently save an automatic backup to local folders and Google Drive (if configured)."""
    if not DB_PATH.exists():
        return
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    latest = None
    for folder in (BACKUPS, LOCAL_BACKUPS):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            dst = folder / f"auto_{stamp}.db"
            backup_db(dst)
            latest = dst
            old = sorted(folder.glob("auto_*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
            for p in old[keep:]:
                p.unlink(missing_ok=True)
        except Exception:
            logging.exception("Auto backup failed for %s", folder)
    if latest:
        upload_backup_to_gdrive(latest, keep=keep)


def restore_db(path):
    try:
        c = sqlite3.connect(path)
        tables = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
        c.close()
    except sqlite3.Error:
        raise ServiceError("الملف ليس نسخة صالحة من قاعدة البيانات")
    if not {"users", "products", "variants", "invoices", "expenses"} <= tables:
        raise ServiceError("الملف ليس نسخة صالحة من قاعدة بيانات Shouezy")
    backup_db(BACKUPS / f"before_restore_{datetime.now():%Y%m%d_%H%M%S}.db")
    engine.dispose()
    shutil.copyfile(path, DB_PATH)


def reset_all_data(uid):
    """Delete all store/test data, images, and rent schedule while preserving user accounts (with auto-backup)."""
    with session_scope() as s:
        _require_admin(s, uid)
    if DB_PATH.exists():
        backup_db(BACKUPS / f"before_reset_{datetime.now():%Y%m%d_%H%M%S}.db")
    with session_scope() as s:
        _require_admin(s, uid)
        for model in (ReturnRec, InvoiceItem, Invoice, Variant, Product, DailyDeduction, Expense,
                      MerchantDebtPayment, MerchantDebt, CustomerLoyalty, Activity):
            s.query(model).delete(synchronize_session=False)
        s.query(Setting).filter(Setting.key.in_(("rent_day", "rent_amount"))).delete(synchronize_session=False)
        _log(s, uid, "مسح جميع بيانات التجربة (مع حفظ نسخة احتياطية تلقائية)")
    set_setting("rent_reset_date", date.today().isoformat())
    if IMAGES.exists():
        for f in IMAGES.iterdir():
            if f.is_file():
                f.unlink(missing_ok=True)

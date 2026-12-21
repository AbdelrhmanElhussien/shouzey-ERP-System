"""Paths and constants."""
import sys
from pathlib import Path

APP_NAME = "Shouezy"
BASE = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
DATA = BASE / "data"
IMAGES = DATA / "images"
BACKUPS = DATA / "backups"
LOCAL_BACKUPS = Path.home() / "Documents" / "Shouezy_Backups"
DB_PATH = DATA / "shouezy.db"
LOG_PATH = DATA / "shouezy.log"
for _p in (DATA, IMAGES, BACKUPS):
    _p.mkdir(parents=True, exist_ok=True)

COLORS = ["أسود", "أبيض", "بيج", "رمادي", "كحلي", "بني", "ذهبي", "فضي", "نحاسي"]
COLOR_HEX = {"أسود": "#111111", "أبيض": "#FFFFFF", "بيج": "#E8D8B9", "رمادي": "#9AA0A6",
             "كحلي": "#1B2A52", "بني": "#7B4A2D", "ذهبي": "#D4AF37", "فضي": "#C0C0C0", "نحاسي": "#B87333"}
SIZES = list(range(37, 46))
PAYMENTS = ["كاش", "فودافون كاش", "إنستاباي", "آجل / جزء منه"]
EXPENSE_CATS = ["إيجار", "كهرباء", "شحن", "إعلانات فيسبوك", "إعلانات تيك توك", "تغليف", "أخرى"]
ROLE_ADMIN = "admin"
ROLE_EMP = "employee"
ROLE_LABELS = {ROLE_ADMIN: "مدير", ROLE_EMP: "موظف"}
DEFAULT_ADMIN = ("admin", "shouezy123")
LOW_STOCK = 5
LOYALTY_POINTS_PER_ITEM = 10
LOYALTY_REDEEM_POINTS = 100
LOYALTY_DISCOUNT_PCT = 0.20

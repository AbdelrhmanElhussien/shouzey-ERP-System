
"""Paths and constants."""
import os
import shutil
import sys
from pathlib import Path

APP_NAME = "Shouezy"
IS_FROZEN = getattr(sys, "frozen", False)

# Project root in development; PyInstaller bundle directory in release.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE = Path(sys._MEIPASS) if IS_FROZEN else PROJECT_ROOT

# Persistent writable data directory.
if IS_FROZEN:
    LOCAL_APP_DATA = Path(
        os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
    )
    DATA = LOCAL_APP_DATA / APP_NAME
else:
    DATA = PROJECT_ROOT / "data"

IMAGES = DATA / "images"
BACKUPS = DATA / "backups"
LOCAL_BACKUPS = Path.home() / "Documents" / "Shouezy_Backups"

DB_PATH = DATA / "shouezy.db"
LOG_PATH = DATA / "shouezy.log"

# Create writable directories.
for folder in (DATA, IMAGES, BACKUPS):
    folder.mkdir(parents=True, exist_ok=True)

# Initialize persistent data from bundled seed files only once.
if IS_FROZEN:
    seed_data = BASE / "data"

    # Never overwrite an existing customer database.
    if not DB_PATH.exists():
        seed_db = seed_data / "shouezy.db"
        if not seed_db.is_file():
            raise FileNotFoundError(
                f"Initial database not found: {seed_db}"
            )

        temp_db = DB_PATH.with_suffix(".db.initializing")
        shutil.copy2(seed_db, temp_db)
        temp_db.replace(DB_PATH)

    # Copy default branding only when the customer has no copy.
    for filename in ("logo.png", "app_icon.ico"):
        source = seed_data / filename
        destination = DATA / filename

        if source.is_file() and not destination.exists():
            shutil.copy2(source, destination)

for _p in (DATA, IMAGES, BACKUPS):
    _p.mkdir(parents=True, exist_ok=True)

COLORS = ["أسود", "أبيض", "بيج", "رمادي", "كحلي", "بني", "ذهبي", "فضي", "نحاسي", "نبيتي", "هفان", "جنزاري"]
COLOR_HEX = {"أسود": "#111111", "أبيض": "#FFFFFF", "بيج": "#E8D8B9", "رمادي": "#9AA0A6",
             "كحلي": "#1B2A52", "بني": "#7B4A2D", "ذهبي": "#D4AF37", "فضي": "#C0C0C0", "نحاسي": "#B87333",
             "نبيتي": "#7B1E3A", "هفان": "#C19A6B", "جنزاري": "#0D6E6E"}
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

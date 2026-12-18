"""Centralized Design Token System for Shouezy ERP — Modern Light Neon."""

# ---------------------------------------------------------------- Primary Colors
PRIMARY_BLUE = "#2563EB"
PRIMARY_BLUE_DARK = "#1D4ED8"
NEON_BLUE = "#00C2FF"
ELECTRIC_PURPLE = "#8B35FF"
NEON_PURPLE = "#A855F7"
DEEP_INDIGO = "#312E81"

# ------------------------------------------------------------- Background Colors
BG_MAIN = "#F5F7FF"
BG_SECONDARY = "#EEF2FF"
BG_CARD = "#FFFFFF"
BG_SIDEBAR = "#F8FAFF"
BG_INPUT = "#FFFFFF"
BG_TABLE_HEADER = "#EEF1FF"
BG_HOVER = "#EEF2FF"
BG_SELECTED = "#E0E7FF"

# ------------------------------------------------------------------- Text Colors
TEXT_PRIMARY = "#172554"
TEXT_SECONDARY = "#64748B"
TEXT_MUTED = "#94A3B8"
TEXT_DISABLED = "#CBD5E1"
WHITE = "#FFFFFF"

# ----------------------------------------------------------------- Status Colors
SUCCESS = "#10B981"
SUCCESS_LIGHT = "#D1FAE5"
SUCCESS_DARK = "#047857"
WARNING = "#F59E0B"
WARNING_LIGHT = "#FEF3C7"
WARNING_DARK = "#B45309"
DANGER = "#F43F5E"
DANGER_LIGHT = "#FFE4E6"
DANGER_DARK = "#BE123C"
INFO = "#0EA5E9"
INFO_LIGHT = "#E0F2FE"
INFO_DARK = "#0369A1"

# ------------------------------------------------------------ Neon Accent Colors
NEON_CYAN = "#00D9FF"
ELECTRIC_VIOLET = "#8B35FF"
NEON_PINK = "#EC4899"
NEON_GREEN = "#00C9A7"
AMBER_GLOW = "#FFAA32"

# ----------------------------------------------------------------------- Borders
BORDER = "#E5EAF7"
BORDER_STRONG = "#CBD5E1"
BORDER_FOCUS = PRIMARY_BLUE

# --------------------------------------------------------------------- Gradients
GRAD_PRIMARY = (
    "qlineargradient(x1:0,y1:0,x2:1,y2:1,"
    "stop:0 #00C2FF,stop:0.5 #2563EB,stop:1 #8B35FF)"
)
GRAD_PRIMARY_HOVER = (
    "qlineargradient(x1:0,y1:0,x2:1,y2:1,"
    "stop:0 #0EA5E9,stop:0.5 #1D4ED8,stop:1 #7C3AED)"
)
GRAD_PURPLE = (
    "qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #C026D3,stop:1 #8B35FF)"
)
GRAD_PINK = (
    "qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #F43F5E,stop:1 #EC4899)"
)
GRAD_CYAN = (
    "qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #00D9FF,stop:1 #0EA5E9)"
)

# -------------------------------------------------------------------- Typography
FONT_STACK = "'Cairo','Tajawal','IBM Plex Sans Arabic','Segoe UI','Tahoma','Arial'"
FONT_SIZE_PAGE_TITLE = 26
FONT_SIZE_SECTION = 18
FONT_SIZE_CARD_TITLE = 14
FONT_SIZE_BODY = 14
FONT_SIZE_SECONDARY = 12
FONT_SIZE_KPI = 26

# ----------------------------------------------------------------------- Spacing
SPACE_XS = 4
SPACE_SM = 8
SPACE_MD = 14
SPACE_LG = 20
SPACE_XL = 24

# ----------------------------------------------------------------- Border Radius
RADIUS_SM = 8
RADIUS_MD = 12
RADIUS_LG = 18
RADIUS_XL = 24
RADIUS_PILL = 999

# ------------------------------------------------------------------- Shadows RGBA
SHADOW_CARD = (37, 99, 235, 18)     # rgba(37, 99, 235, 0.07)
SHADOW_HOVER = (37, 99, 235, 31)    # rgba(37, 99, 235, 0.12)
SHADOW_PRIMARY = (139, 53, 255, 51) # rgba(139, 53, 255, 0.20)

# -------------------------------------------------------------------- Dimensions
SIDEBAR_WIDTH = 264
BTN_HEIGHT = 40
INPUT_HEIGHT = 38
ICON_SM = 16
ICON_MD = 20
ICON_LG = 22
ICON_KPI = 24

# --------------------------------------------------------------- Semantic Accents
ACCENT_SALES = PRIMARY_BLUE
ACCENT_PROFIT = SUCCESS
ACCENT_EXPENSES = DANGER
ACCENT_SHIPPING = ELECTRIC_PURPLE
ACCENT_COST = WARNING
ACCENT_RETURNS = AMBER_GLOW
ACCENT_CREDIT = INFO
ACCENT_DEBTS = NEON_PINK

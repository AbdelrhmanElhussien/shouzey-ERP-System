"""Centralized Design Token System for Shouezy ERP — Modern Blue Purple Light UI."""

# --------------------------------------------------------- Primary Brand Colors
PRIMARY_BLUE = "#109AF8"
MIDDLE_BLUE = "#246DEB"
PRIMARY_PURPLE = "#4A52F1"
DEEP_PURPLE = "#6338E8"
DARK_NAVY = "#172554"
SECONDARY_NAVY = "#263B63"

# Compatibility aliases for existing references
PRIMARY_BLUE_DARK = MIDDLE_BLUE
NEON_BLUE = PRIMARY_BLUE
ELECTRIC_PURPLE = PRIMARY_PURPLE
NEON_PURPLE = DEEP_PURPLE
DEEP_INDIGO = DARK_NAVY

# ------------------------------------------------------------- Background Colors
BG_MAIN = "#F1F6FC"
BG_SECONDARY = "#F7F9FF"
BG_CARD = "#FFFFFF"
BG_SIDEBAR = "#14243A"
BG_SIDEBAR_SURFACE = "#1C314D"
BG_SIDEBAR_HOVER = "#1E3554"
BG_INPUT = "#FFFFFF"
BG_TABLE_HEADER = "#EEF3FC"
BG_HOVER = "#EEF3FC"
BG_SELECTED = "#E0ECFF"

# ------------------------------------------------------------------- Text Colors
TEXT_PRIMARY = "#172554"
TEXT_SECONDARY = "#64748B"
TEXT_MUTED = "#94A3B8"
TEXT_DISABLED = "#CBD5E1"
WHITE = "#FFFFFF"

# --------------------------------------------------------------- Semantic Colors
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

# Accent aliases
NEON_CYAN = PRIMARY_BLUE
ELECTRIC_VIOLET = PRIMARY_PURPLE
NEON_PINK = DANGER
NEON_GREEN = SUCCESS
AMBER_GLOW = WARNING

# ----------------------------------------------------------------------- Borders
BORDER = "#E2E8F5"
BORDER_STRONG = "#CBD5E1"
BORDER_FOCUS = MIDDLE_BLUE

# --------------------------------------------------------------------- Gradients
# 100deg Left-to-Right Blue -> Purple brand gradient
GRAD_PRIMARY = (
    "qlineargradient(x1:0,y1:0,x2:1,y2:0.18,"
    "stop:0 #109AF8,stop:0.55 #246DEB,stop:1 #4A52F1)"
)
GRAD_PRIMARY_HOVER = (
    "qlineargradient(x1:0,y1:0,x2:1,y2:0.18,"
    "stop:0 #0B8CE5,stop:0.55 #1D5FD6,stop:1 #3F46DB)"
)
GRAD_PURPLE = (
    "qlineargradient(x1:0,y1:0,x2:1,y2:0.18,stop:0 #4A52F1,stop:1 #6338E8)"
)

# -------------------------------------------------------------------- Typography
FONT_STACK = "'Cairo','Tajawal','IBM Plex Sans Arabic','Segoe UI','Tahoma','Arial'"
FONT_SIZE_PAGE_TITLE = 27
FONT_SIZE_SECTION = 18
FONT_SIZE_CARD_TITLE = 15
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
RADIUS_NAV = 14
RADIUS_LG = 18
RADIUS_XL = 24
RADIUS_PILL = 999

# ------------------------------------------------------------------- Shadows RGBA
SHADOW_CARD = (37, 99, 235, 18)     # rgba(37, 99, 235, 0.07)
SHADOW_HOVER = (37, 99, 235, 31)    # rgba(37, 99, 235, 0.12)
SHADOW_PRIMARY = (36, 109, 235, 51)

# -------------------------------------------------------------------- Dimensions
SIDEBAR_WIDTH = 264
BTN_HEIGHT = 40
INPUT_HEIGHT = 38
ICON_SM = 16
ICON_MD = 20
ICON_LG = 22
ICON_KPI = 24

# --------------------------------------------------------------- Semantic Accents
ACCENT_SALES = MIDDLE_BLUE
ACCENT_PROFIT = SUCCESS
ACCENT_EXPENSES = DANGER
ACCENT_SHIPPING = PRIMARY_PURPLE
ACCENT_COST = WARNING
ACCENT_RETURNS = WARNING
ACCENT_CREDIT = INFO
ACCENT_DEBTS = DANGER

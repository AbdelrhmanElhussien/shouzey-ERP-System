"""Global QSS stylesheet built from centralized Modern Blue Purple Light UI tokens."""
from . import theme as T

STYLE = f"""
QWidget {{
    font-family: {T.FONT_STACK};
    font-size: {T.FONT_SIZE_BODY}px;
    color: {T.TEXT_PRIMARY};
}}
QMainWindow, QDialog, QWidget#page {{
    background: {T.BG_MAIN};
}}
QWidget#transparent {{
    background: transparent;
}}

/* Cards & surfaces */
QFrame#card {{
    background: {T.BG_CARD};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_LG}px;
}}
QFrame#chip {{
    background: {T.BG_SECONDARY};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_MD}px;
}}
QFrame#profileCard {{
    background: {T.BG_SECONDARY};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_MD}px;
}}
QFrame#sidebarProfile {{
    background: {T.BG_SIDEBAR_SURFACE};
    border: 1px solid #243C5C;
    border-radius: {T.RADIUS_NAV}px;
}}
QFrame#totalCard {{
    background: {T.BG_TABLE_HEADER};
    border: 1px solid #C7D7FA;
    border-radius: {T.RADIUS_MD}px;
}}

/* Dark Navy Sidebar (Right side in RTL) */
QWidget#sidebar {{
    background: {T.BG_SIDEBAR};
    border-left: 1px solid #1E3350;
}}
QWidget#navbox {{
    background: transparent;
}}
QPushButton#nav {{
    background: transparent;
    color: #E2E8F0;
    text-align: right;
    padding: 11px 16px;
    border-radius: {T.RADIUS_NAV}px;
    font-size: 14px;
    font-weight: 500;
    border: none;
    min-height: 22px;
}}
QPushButton#nav:hover {{
    background: {T.BG_SIDEBAR_HOVER};
    color: {T.WHITE};
}}
QPushButton#nav:checked {{
    background: {T.GRAD_PRIMARY};
    color: {T.WHITE};
    font-weight: bold;
}}
QPushButton#sidebtn {{
    background: {T.BG_SIDEBAR_SURFACE};
    color: #E2E8F0;
    text-align: right;
    padding: 9px 14px;
    border-radius: {T.RADIUS_MD}px;
    border: 1px solid #243C5C;
    font-size: 13px;
    font-weight: 500;
}}
QPushButton#sidebtn:hover {{
    background: {T.BG_SIDEBAR_HOVER};
    color: {T.WHITE};
    border: 1px solid #355680;
}}
QPushButton#sidebtnDanger {{
    background: rgba(244, 63, 94, 0.16);
    color: #FDA4AF;
    text-align: right;
    padding: 9px 14px;
    border-radius: {T.RADIUS_MD}px;
    border: 1px solid rgba(244, 63, 94, 0.30);
    font-size: 13px;
    font-weight: 600;
}}
QPushButton#sidebtnDanger:hover {{
    background: rgba(244, 63, 94, 0.28);
    color: {T.WHITE};
}}
QPushButton#logo {{
    background: transparent;
    border: none;
    color: {T.WHITE};
    font-size: 23px;
    font-weight: bold;
    padding: 6px;
    border-radius: {T.RADIUS_MD}px;
}}
QPushButton#logo:hover {{
    background: {T.BG_SIDEBAR_SURFACE};
}}

/* Buttons */
QPushButton[kind="primary"] {{
    background: {T.GRAD_PRIMARY};
    color: {T.WHITE};
    border: none;
    border-radius: {T.RADIUS_MD}px;
    padding: 9px 20px;
    min-height: 22px;
    font-weight: bold;
}}
QPushButton[kind="primary"]:hover {{
    background: {T.GRAD_PRIMARY_HOVER};
}}
QPushButton[kind="primary"]:disabled {{
    background: {T.TEXT_DISABLED};
    color: {T.WHITE};
}}
QPushButton[kind="flat2"] {{
    background: {T.BG_TABLE_HEADER};
    color: {T.DARK_NAVY};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_MD}px;
    padding: 8px 16px;
    min-height: 22px;
    font-weight: 600;
}}
QPushButton[kind="flat2"]:hover {{
    background: {T.BG_SELECTED};
    border: 1px solid #BFDBFE;
}}
QPushButton[kind="flat2"]:disabled {{
    background: {T.BG_MAIN};
    color: {T.TEXT_DISABLED};
}}
QPushButton[kind="success"] {{
    background: {T.SUCCESS_LIGHT};
    color: {T.SUCCESS_DARK};
    border: 1px solid #A7F3D0;
    border-radius: {T.RADIUS_MD}px;
    padding: 8px 16px;
    min-height: 22px;
    font-weight: 600;
}}
QPushButton[kind="success"]:hover {{
    background: #A7F3D0;
}}
QPushButton[kind="danger"] {{
    background: {T.DANGER_LIGHT};
    color: {T.DANGER_DARK};
    border: 1px solid #FECDD3;
    border-radius: {T.RADIUS_MD}px;
    padding: 8px 16px;
    min-height: 22px;
    font-weight: 600;
}}
QPushButton[kind="danger"]:hover {{
    background: #FECDD3;
}}
QPushButton[kind="danger"]:disabled {{
    background: {T.BG_MAIN};
    color: {T.TEXT_DISABLED};
    border: 1px solid {T.BORDER};
}}
QPushButton[kind="mini"] {{
    background: {T.BG_TABLE_HEADER};
    color: {T.DARK_NAVY};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_SM}px;
    font-weight: bold;
    padding: 0px;
}}
QPushButton[kind="mini"]:hover {{
    background: {T.BG_SELECTED};
    color: {T.MIDDLE_BLUE};
}}

/* Inputs */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit {{
    background: {T.BG_INPUT};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_MD}px;
    padding: 6px 12px;
    min-height: 24px;
    color: {T.TEXT_PRIMARY};
    selection-background-color: {T.BG_SELECTED};
    selection-color: {T.TEXT_PRIMARY};
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QDateEdit:focus {{
    border: 1.5px solid {T.MIDDLE_BLUE};
    background: {T.BG_CARD};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background: {T.BG_CARD};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_SM}px;
    selection-background-color: {T.BG_SELECTED};
    selection-color: {T.MIDDLE_BLUE};
    padding: 4px;
}}

/* Tables */
QTableWidget {{
    background: {T.BG_CARD};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_MD}px;
    gridline-color: {T.BG_TABLE_HEADER};
    alternate-background-color: {T.BG_SECONDARY};
    color: {T.TEXT_PRIMARY};
    outline: 0;
}}
QHeaderView::section {{
    background: {T.BG_TABLE_HEADER};
    color: {T.DARK_NAVY};
    border: none;
    border-bottom: 1px solid {T.BORDER};
    padding: 10px 8px;
    font-weight: bold;
    font-size: 13px;
}}
QTableWidget::item {{
    padding: 6px;
    border-bottom: 1px solid #F1F5F9;
}}
QTableWidget::item:hover {{
    background: {T.BG_HOVER};
}}
QTableWidget::item:selected {{
    background: {T.BG_SELECTED};
    color: {T.TEXT_PRIMARY};
}}

/* Product list grid */
QListWidget {{
    background: {T.BG_MAIN};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_MD}px;
    padding: 6px;
    outline: 0;
}}
QListWidget::item {{
    background: {T.BG_CARD};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_MD}px;
    padding: 8px;
    margin: 4px;
    color: {T.TEXT_PRIMARY};
}}
QListWidget::item:hover {{
    border: 1px solid {T.PRIMARY_BLUE};
    background: {T.BG_SECONDARY};
}}
QListWidget::item:selected {{
    background: {T.BG_TABLE_HEADER};
    border: 1.5px solid {T.MIDDLE_BLUE};
    color: {T.DARK_NAVY};
    font-weight: bold;
}}

/* Tabs */
QTabWidget::pane {{
    border: none;
    background: transparent;
}}
QTabBar::tab {{
    background: {T.BG_CARD};
    color: {T.TEXT_SECONDARY};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_MD}px;
    padding: 9px 20px;
    margin-left: 8px;
    font-weight: 600;
}}
QTabBar::tab:hover {{
    background: {T.BG_HOVER};
    color: {T.MIDDLE_BLUE};
}}
QTabBar::tab:selected {{
    background: {T.GRAD_PRIMARY};
    color: {T.WHITE};
    border: none;
}}

/* Scrollbars */
QScrollArea {{
    border: none;
    background: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #CBD5E1;
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: #94A3B8;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    height: 8px;
    background: transparent;
}}
QScrollBar::handle:horizontal {{
    background: #CBD5E1;
    border-radius: 4px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* Progress bar */
QProgressBar {{
    background: {T.BG_TABLE_HEADER};
    border: none;
    border-radius: {T.RADIUS_PILL}px;
    text-align: center;
    font-weight: bold;
    color: {T.TEXT_PRIMARY};
}}
QProgressBar::chunk {{
    background: {T.GRAD_PRIMARY};
    border-radius: {T.RADIUS_PILL}px;
}}

/* Labels */
QLabel#title {{
    font-size: {T.FONT_SIZE_PAGE_TITLE}px;
    font-weight: bold;
    color: {T.TEXT_PRIMARY};
}}
QLabel#sectionTitle {{
    font-size: {T.FONT_SIZE_SECTION}px;
    font-weight: bold;
    color: {T.TEXT_PRIMARY};
}}
QLabel#cardTitle {{
    font-size: {T.FONT_SIZE_CARD_TITLE}px;
    font-weight: 600;
    color: {T.TEXT_PRIMARY};
}}
QLabel#muted {{
    color: {T.TEXT_SECONDARY};
    font-size: 13px;
}}
QLabel#subtle {{
    color: {T.TEXT_MUTED};
    font-size: {T.FONT_SIZE_SECONDARY}px;
}}

/* Tooltip & MessageBox */
QToolTip {{
    background: {T.DARK_NAVY};
    color: {T.WHITE};
    border: none;
    border-radius: {T.RADIUS_SM}px;
    padding: 6px 10px;
}}
QMessageBox {{
    background: {T.BG_CARD};
}}
QMenu {{
    background: {T.BG_CARD};
    border: 1px solid {T.BORDER};
    border-radius: {T.RADIUS_SM}px;
    padding: 4px;
}}
QMenu::item:selected {{
    background: {T.BG_SELECTED};
    color: {T.MIDDLE_BLUE};
}}
"""

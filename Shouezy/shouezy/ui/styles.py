GRAD = "qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #FF2E63,stop:1 #FF6B9D)"

STYLE = """
QWidget { font-family: 'Segoe UI','Tahoma','Arial'; font-size: 14px; color: #1F2330; }
QMainWindow, QDialog, QWidget#page { background: #F6F7FB; }
QFrame#card { background: white; border-radius: 20px; }
QWidget#sidebar { background: #0E0E12; }
QWidget#sidebar QLabel { color: white; }
QWidget#navbox { background: transparent; }
QPushButton#nav { background: transparent; color: #C9CBD6; text-align: right; padding: 12px 16px;
    border-radius: 12px; font-size: 15px; border: none; }
QPushButton#nav:hover { background: #1E1E27; }
QPushButton#nav:checked { background: %(g)s; color: white; font-weight: bold; }
QPushButton#sidebtn { background: #1A1A22; color: #E6E7EE; text-align: right; padding: 10px 14px;
    border-radius: 10px; border: none; }
QPushButton#sidebtn:hover { background: #262632; }
QPushButton#logo { background: transparent; border: none; color: white; font-size: 26px; font-weight: bold; }
QPushButton[kind="primary"] { background: %(g)s; color: white; border: none; border-radius: 12px;
    padding: 10px 20px; font-weight: bold; }
QPushButton[kind="primary"]:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #E8204F,stop:1 #F25A8E); }
QPushButton[kind="primary"]:disabled { background: #D5D7E0; }
QPushButton[kind="flat2"] { background: #ECEEF5; border: none; border-radius: 10px; padding: 8px 14px; }
QPushButton[kind="flat2"]:hover { background: #E0E3EE; }
QPushButton[kind="danger"] { background: #FFE5EA; color: #D6254F; border: none; border-radius: 10px; padding: 8px 14px; }
QPushButton[kind="danger"]:hover { background: #FFD2DB; }
QPushButton[kind="mini"] { background: #ECEEF5; border: none; border-radius: 8px; font-weight: bold; }
QPushButton[kind="mini"]:hover { background: #FFE0EA; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit { background: white; border: 1px solid #DDE0EA;
    border-radius: 10px; padding: 6px 10px; min-height: 22px; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QDateEdit:focus { border: 1px solid #FF2E63; }
QTableWidget { background: white; border: 1px solid #EEF0F6; border-radius: 12px; gridline-color: #EEF0F6;
    alternate-background-color: #FAFAFD; }
QHeaderView::section { background: #F1F2F8; border: none; padding: 10px; font-weight: bold; }
QTableWidget::item:selected { background: #FFE0EA; color: #1F2330; }
QListWidget { background: white; border: 1px solid #EEF0F6; border-radius: 12px; }
QListWidget::item { border-radius: 10px; padding: 4px; }
QListWidget::item:selected { background: #FFE0EA; color: #1F2330; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #C9CCD8; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { height: 10px; background: transparent; }
QScrollBar::handle:horizontal { background: #C9CCD8; border-radius: 4px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QLabel#title { font-size: 24px; font-weight: bold; }
QLabel#muted { color: #7A7F93; }
""" % {"g": GRAD}

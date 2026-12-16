# Shouezy ERP 👠
Offline Arabic (RTL) desktop ERP + POS for a shoe store.
Python 3 · PySide6 · SQLite · SQLAlchemy · Pillow · OpenPyXL

## Project structure
```
main.py                  entry point
requirements.txt
shouezy/
  config.py              paths, colors, sizes, payment methods, expense categories
  database.py            SQLAlchemy models + init_db() (creates tables + default admin)
  security.py            PBKDF2 password hashing
  services.py            all business logic (auth, users, inventory, sales, returns,
                         expenses, reports, activity log, Excel export, backup/restore)
  ui/
    styles.py            global stylesheet (colors, gradients, 20px cards)
    widgets.py           Card, tables, dialogs helpers, error handling
    dialogs.py           product / stock grid / user / password / invoice dialogs
    login.py             login screen
    main_window.py       right-hand scrolling sidebar + page stack
    pages_a.py           Dashboard, Inventory, POS
    pages_b.py           Invoices, Returns, Expenses, Reports, Employees, Activity, Settings
    app.py               session / login / logout controller
data/                    created on first run: shouezy.db, images/, backups/, logo.png, shouezy.log
```

## Install & run (VS Code)
1. Install Python 3.10+ (tick "Add to PATH") and open the folder in VS Code.
2. Terminal → create a virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Select the interpreter (Ctrl+Shift+P → *Python: Select Interpreter* → `.venv`).
4. Run: `python main.py` (or press F5).

First login: **admin / shouezy123** – you will be forced to choose a new password.

## Build a Windows EXE
```
pip install pyinstaller
pyinstaller --noconfirm --windowed --name Shouezy main.py
```
The app is in `dist\Shouezy\Shouezy.exe`. The `data` folder (database, images, backups) is created
next to the EXE, so keep that folder when you move/update the program.

## Quick usage
- **Logo**: click the logo at the top of the sidebar to choose an image (also shown on login).
- **Inventory**: admin adds models (name, prices, image, quantity per color × size 37–45). Everyone can
  change quantities with + / − or by typing, delete a size, add colors/sizes, change the image.
  Sizes with quantity ≤ 1 are highlighted red and listed on the dashboard.
- **POS**: search → pick model → color → size → add. Discount, shipping, payment (Cash / Vodafone Cash /
  InstaPay), customer name + WhatsApp. Completing the sale deducts stock and saves the invoice with the seller.
- **Returns**: pick an invoice → return one item (quantity) or the whole invoice. Stock is restored and
  sales/profit are reduced proportionally (including the invoice discount share).
- **Admin only**: expenses, profit reports, employees, activity log (filter by employee), settings/backup.
- **Backup**: Settings → Excel export (all sheets, Arabic/RTL), full DB backup, restore (the app closes after restore;
  a copy of the previous DB is kept in `data/backups`).

## Accounting rules
- Sales = invoice total (items − discount + shipping). Profit = items − discount − purchase cost (shipping is pass-through).
- Return refund = item price × qty × (1 − discount share); the same refund minus cost is deducted from profit.
- Net profit = gross profit (after returns) − expenses.

## Notes
- Session: every launch starts on the login screen; closing or logging out ends the active session.
- Employees: sell, adjust inventory, process returns; they cannot see purchase prices, profits, expenses or employees.

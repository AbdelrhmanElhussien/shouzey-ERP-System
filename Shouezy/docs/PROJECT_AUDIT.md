# Shouezy ERP — Repository Audit & Implementation Plan

> **Audit scope:** Full read-only inspection of `Shouezy/` (`main.py`, `requirements.txt`, `README.md`, `shouezy/*.py`, `shouezy/ui/*.py`). No existing files were modified or deleted.

---

## 1. What Is Already Implemented

- **Application Entry & Styling** (`main.py`, `shouezy/config.py`, `shouezy/ui/styles.py`, `shouezy/ui/widgets.py`)
  - PySide6 desktop app configured for Arabic (RTL) layout (`Qt.RightToLeft`) with custom QSS theme, `Card` / `StatCard` components, table helpers, and `@safe` error-handling decorator.
- **Authentication & Session Management** (`shouezy/security.py`, `shouezy/services.py`, `shouezy/ui/login.py`, `shouezy/ui/app.py`)
  - PBKDF2-HMAC-SHA256 password hashing with 16-byte random salt and 120,000 iterations.
  - Default admin seeding (`admin` / `shouezy123`) with forced password change on first login (`must_change`).
  - Persistent local session stored in `settings` (`session_user`).
- **Role-Based Access Control** (`shouezy/config.py`, `shouezy/ui/main_window.py`, `shouezy/services.py`)
  - `admin` vs `employee` roles enforced in both UI navigation and service-layer `_require_admin` checks.
- **Inventory Management** (`shouezy/ui/pages_a.py`, `shouezy/ui/dialogs.py`, `shouezy/services.py`)
  - Product CRUD (name, purchase/selling price, image resized/saved as `.jpg` in `data/images/`).
  - Color × Size (37–45) variant matrix (`StockGrid`), inline quantity editing (`SizeChip`), variant deletion, and low-stock alerts (`qty <= 1`).
- **Point of Sale (POS)** (`shouezy/ui/pages_a.py`, `shouezy/services.py`)
  - Product search, icon-mode product grid, color/size/quantity selection with cart-aware available stock calculation.
  - Cart management, discount, shipping, payment method (`كاش`, `فودافون كاش`, `إنستاباي`), customer name & WhatsApp validation, atomic `create_sale()` with stock deduction and `INV-00001` numbering.
- **Invoices & Returns** (`shouezy/ui/pages_b.py`, `shouezy/ui/dialogs.py`, `shouezy/services.py`)
  - Invoice listing with search, period filter, and employee filter; `InvoiceDialog` detail view.
  - Partial item return and full invoice return with proportional discount-share refund calculation (`_do_return`), stock restoration, and `ReturnRec` tracking.
- **Expenses, Reports, Activity Log, & Settings** (`shouezy/ui/pages_b.py`, `shouezy/services.py`)
  - Expense CRUD by category; date-range `period_report()` (sales, returns, net sales, gross profit, expenses, net profit, by-employee, by-category).
  - Activity log with employee filter; custom store logo; multi-sheet RTL Excel export (`export_excel`); SQLite online backup (`backup_db`) and restore (`restore_db`).

---

## 2. What Is Partially Implemented

- **Customer Data**: `customer_name` and `whatsapp` are stored as plain strings on `Invoice`—there is no `Customer` model, customer history, or repeat-buyer lookup.
- **Image Lifecycle**: `store_image()` saves new UUID `.jpg` files in `data/images/`, but old image files are never deleted when a product image is replaced or a product is soft-deleted.
- **Session Persistence**: `session_user` in `settings` is global to the database file rather than scoped per OS user/machine.

---

## 3. What Is Missing

- **Automated Test Suite**: No unit, integration, or UI tests (`pytest` / `unittest`) exist in the repository.
- **Database Migration System**: No Alembic or schema-versioning mechanism; only `Base.metadata.create_all(engine)`.
- **Invoice Printing / PDF Export**: `InvoiceDialog` only renders on screen; no receipt printing or PDF generation.
- **Barcode / SKU Support**: Products can only be searched by name.
- **Pagination / Virtualization**: `InventoryPage` builds a `ProductCard` for every active product at once; `list_invoices` and `list_activity` hard-cap at `1000` rows without pagination.

---

## 4. What Is Broken / Latent Bugs

- **Excel Export N+1 & Null Risk** (`shouezy/services.py:528`): `export_excel()` calls `s.get(Invoice, r.invoice_id).number` inside a loop over all `ReturnRec` rows (N+1 query, and raises `AttributeError` if an invoice is missing).
- **Inventory Search Performance** (`shouezy/ui/pages_a.py:214,230`): `InventoryPage.refresh()` destroys and rebuilds the entire `QScrollArea` widget tree on every keystroke in the search box.
- **Unparented Error Dialogs** (`shouezy/ui/widgets.py:59`): `@safe` calls `warn(None, str(e))`, which can cause warning dialogs to appear unparented or behind the active window.
- **Rapid DB Writes on SpinBox** (`shouezy/ui/pages_a.py:105,113`): `SizeChip` connects `valueChanged` directly to `services.set_qty()`, triggering a SQLite commit and activity log entry on every single step.

---

## 5. What Needs Refactoring

- **Monolithic `services.py` (562 lines)**: Mixes auth, users, inventory, sales, returns, expenses, reports, Excel export, and backup/restore. Should be split into focused modules (e.g., `services/auth.py`, `services/inventory.py`, `services/sales.py`, `services/reports.py`, `services/backup.py`).
- **Grouped UI Modules (`pages_a.py` 463 lines, `pages_b.py` 404 lines)**: Unrelated pages are bundled together; splitting into one module per page will improve maintainability.
- **Detached ORM Objects**: `services.py` returns SQLAlchemy ORM instances (`User`, `Product`) to the UI, relying on `expire_on_commit=False`. Returning DTOs/dataclasses or dicts consistently would prevent accidental lazy-load errors.
- **Hardcoded Domain Lists** (`shouezy/config.py`): `COLORS`, `SIZES`, `PAYMENTS`, and `EXPENSE_CATS` are hardcoded constants rather than configurable settings.

---

## 6. Database Migration & Data-Loss Risks

- **No Schema Migration Path**: `Base.metadata.create_all(engine)` does not alter existing tables. Any future column addition, rename, or type change on `users`, `products`, `variants`, `invoices`, `invoice_items`, `returns`, `expenses`, `activity`, or `settings` will fail against existing `data/shouezy.db` files unless an explicit migration script (e.g., Alembic or versioned `PRAGMA user_version` migrations) is introduced.
- **Restore Overwrite Risk**: `restore_db()` disposes the SQLAlchemy engine and overwrites `DB_PATH` with `shutil.copyfile`. While it creates a `before_restore_*.db` backup first, any subsequent UI action before the app exits could hit the replaced file.
- **No Scheduled/Automatic Backups**: Backups are manual (or pre-restore only); a corrupted disk or accidental deletion between manual backups risks data loss.

---

## 7. Prioritized Implementation Plan

1. **Priority 1 — Safety & Baseline (Non-Destructive)**
   - Add a `pytest` test suite covering `services.py` (auth, inventory, sales, returns, reports, backup/restore) using an in-memory/temp SQLite DB.
   - Fix latent bugs: `export_excel()` N+1/null check, `@safe` dialog parenting, and debounced `InventoryPage` search.
2. **Priority 2 — Database Versioning**
   - Introduce lightweight schema versioning (`PRAGMA user_version` or Alembic) before any schema changes, ensuring existing `data/shouezy.db` files migrate safely without data loss.
3. **Priority 3 — Modular Refactoring**
   - Split `services.py`, `pages_a.py`, and `pages_b.py` into clean, single-responsibility modules.
4. **Priority 4 — Feature Enhancements**
   - Implement user-requested modifications (pending your specific list of changes).

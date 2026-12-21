"""SQLAlchemy models and database initialisation."""
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import (Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String,
                        UniqueConstraint, create_engine)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from .config import DB_PATH, DEFAULT_ADMIN, ROLE_ADMIN
from .security import hash_password

Base = declarative_base()
engine = create_engine(f"sqlite:///{DB_PATH}")
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    username = Column(String(80), unique=True, nullable=False)
    password_hash = Column(String(300), nullable=False)
    role = Column(String(20), nullable=False, default="employee")
    must_change = Column(Boolean, default=False)
    active = Column(Boolean, default=True)


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    purchase_price = Column(Float, default=0)
    selling_price = Column(Float, default=0)
    image = Column(String(200))
    active = Column(Boolean, default=True)
    variants = relationship("Variant", back_populates="product", cascade="all, delete-orphan",
                            order_by="Variant.size")


class Variant(Base):
    __tablename__ = "variants"
    __table_args__ = (UniqueConstraint("product_id", "color", "size"),)
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    color = Column(String(30), nullable=False)
    size = Column(Integer, nullable=False)
    qty = Column(Integer, default=0, nullable=False)
    product = relationship("Product", back_populates="variants")


class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True)
    number = Column(String(30))
    date = Column(DateTime, default=datetime.now)
    user_id = Column(Integer, ForeignKey("users.id"))
    customer_name = Column(String(150))
    whatsapp = Column(String(30))
    payment = Column(String(30))
    subtotal = Column(Float, default=0)
    discount = Column(Float, default=0)
    shipping = Column(Float, default=0)
    total = Column(Float, default=0)
    paid_amount = Column(Float, default=0)
    cost = Column(Float, default=0)
    wa_sent_at = Column(DateTime)
    followup_sent_at = Column(DateTime)
    user = relationship("User")
    items = relationship("InvoiceItem", back_populates="invoice", order_by="InvoiceItem.id")


class InvoiceItem(Base):
    __tablename__ = "invoice_items"
    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    product_id = Column(Integer, nullable=False)
    product_name = Column(String(150))
    color = Column(String(30))
    size = Column(Integer)
    qty = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    cost = Column(Float, nullable=False)
    returned_qty = Column(Integer, default=0)
    invoice = relationship("Invoice", back_populates="items")


class ReturnRec(Base):
    __tablename__ = "returns"
    id = Column(Integer, primary_key=True)
    date = Column(DateTime, default=datetime.now)
    invoice_id = Column(Integer, ForeignKey("invoices.id"))
    item_id = Column(Integer, ForeignKey("invoice_items.id"))
    qty = Column(Integer)
    amount = Column(Float)
    profit = Column(Float)
    user_id = Column(Integer, ForeignKey("users.id"))
    user = relationship("User")


class Expense(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True)
    category = Column(String(50), nullable=False)
    amount = Column(Float, nullable=False)
    date = Column(Date, nullable=False)
    note = Column(String(200))
    user_id = Column(Integer, ForeignKey("users.id"))
    user = relationship("User")


class Activity(Base):
    __tablename__ = "activity"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(300))
    date = Column(DateTime, default=datetime.now)


class Setting(Base):
    __tablename__ = "settings"
    key = Column(String(50), primary_key=True)
    value = Column(String(500))


class MerchantDebt(Base):
    __tablename__ = "merchant_debts"
    id = Column(Integer, primary_key=True)
    merchant_name = Column(String(150), nullable=False)
    phone = Column(String(30))
    total_debt = Column(Float, default=0, nullable=False)
    paid_amount = Column(Float, default=0, nullable=False)
    date = Column(Date, nullable=False)
    due_date = Column(Date)
    note = Column(String(200))
    active = Column(Boolean, default=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    user = relationship("User")
    payments = relationship("MerchantDebtPayment", back_populates="debt",
                            order_by="MerchantDebtPayment.date.desc()")


class MerchantDebtPayment(Base):
    __tablename__ = "merchant_debt_payments"
    id = Column(Integer, primary_key=True)
    debt_id = Column(Integer, ForeignKey("merchant_debts.id"), nullable=False)
    merchant_name = Column(String(150), nullable=False)
    kind = Column(String(20), default="payment")
    amount = Column(Float, nullable=False)
    date = Column(DateTime, default=datetime.now)
    note = Column(String(200))
    user_id = Column(Integer, ForeignKey("users.id"))
    debt = relationship("MerchantDebt", back_populates="payments")
    user = relationship("User")


class DailyDeduction(Base):
    __tablename__ = "daily_deductions"
    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False)
    amount = Column(Float, nullable=False)
    purpose = Column(String(150), nullable=False)
    note = Column(String(200))
    user_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.now)
    user = relationship("User")


class CustomerLoyalty(Base):
    __tablename__ = "customer_loyalty"
    id = Column(Integer, primary_key=True)
    whatsapp = Column(String(30), unique=True, nullable=False)
    name = Column(String(150))
    points = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime, default=datetime.now)


@contextmanager
def session_scope():
    s = SessionLocal()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def init_db():
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        cols = {r[1] for r in conn.exec_driver_sql("PRAGMA table_info(invoices)").fetchall()}
        if "paid_amount" not in cols:
            conn.exec_driver_sql("ALTER TABLE invoices ADD COLUMN paid_amount FLOAT DEFAULT 0")
            conn.exec_driver_sql("UPDATE invoices SET paid_amount = total WHERE paid_amount = 0 OR paid_amount IS NULL")
        if "wa_sent_at" not in cols:
            conn.exec_driver_sql("ALTER TABLE invoices ADD COLUMN wa_sent_at DATETIME")
        if "followup_sent_at" not in cols:
            conn.exec_driver_sql("ALTER TABLE invoices ADD COLUMN followup_sent_at DATETIME")
        mcols = {r[1] for r in conn.exec_driver_sql("PRAGMA table_info(merchant_debts)").fetchall()}
        if "phone" not in mcols:
            conn.exec_driver_sql("ALTER TABLE merchant_debts ADD COLUMN phone VARCHAR(30)")
        if "due_date" not in mcols:
            conn.exec_driver_sql("ALTER TABLE merchant_debts ADD COLUMN due_date DATE")
        if "active" not in mcols:
            conn.exec_driver_sql("ALTER TABLE merchant_debts ADD COLUMN active BOOLEAN DEFAULT 1")
            conn.exec_driver_sql("UPDATE merchant_debts SET active = 1 WHERE active IS NULL")
    with session_scope() as s:
        if s.query(User).count() == 0:
            s.add(User(name="المدير", username=DEFAULT_ADMIN[0], role=ROLE_ADMIN, must_change=True,
                       password_hash=hash_password(DEFAULT_ADMIN[1])))

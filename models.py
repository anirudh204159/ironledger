from sqlalchemy import Column, Integer, String, DECIMAL, Date, Enum, ForeignKey, TIMESTAMP, JSON
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    phone = Column(String(15))
    ssn_last_four = Column(String(4), nullable=False)
    date_of_birth = Column(Date, nullable=False)
    balance = Column(DECIMAL(15, 2), default=0.00)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())


class Stock(Base):
    __tablename__ = "stocks"

    stock_id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(10), nullable=False, unique=True)
    company_name = Column(String(100), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())


class Order(Base):
    __tablename__ = "orders"

    order_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    stock_id = Column(Integer, ForeignKey("stocks.stock_id"), nullable=False)
    side = Column(Enum("BUY", "SELL"), nullable=False)
    order_type = Column(Enum("LIMIT", "MARKET"), nullable=False)
    price = Column(DECIMAL(15, 2))
    quantity = Column(Integer, nullable=False)
    filled_quantity = Column(Integer, default=0)
    status = Column(Enum("OPEN", "PARTIALLY_FILLED", "FILLED", "CANCELLED"), default="OPEN")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    time_in_force = Column(Enum("DAY", "GTC", "IOC", "FOK"), default="DAY")


class Trade(Base):
    __tablename__ = "trades"

    trade_id = Column(Integer, primary_key=True, autoincrement=True)
    buy_order_id = Column(Integer, ForeignKey("orders.order_id"), nullable=False)
    sell_order_id = Column(Integer, ForeignKey("orders.order_id"), nullable=False)
    stock_id = Column(Integer, ForeignKey("stocks.stock_id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(DECIMAL(15, 2), nullable=False)
    executed_at = Column(TIMESTAMP, server_default=func.now())


class Holding(Base):
    __tablename__ = "holdings"

    holding_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    stock_id = Column(Integer, ForeignKey("stocks.stock_id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=0)


class Event(Base):
    __tablename__ = "events"

    event_id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(Enum(
        'ORDER_PLACED', 'ORDER_MATCHED', 'ORDER_PARTIALLY_FILLED',
        'ORDER_FILLED', 'ORDER_CANCELLED', 'TRADE_EXECUTED',
        'BALANCE_UPDATED', 'HOLDING_UPDATED'
    ), nullable=False)
    user_id = Column(Integer, ForeignKey("users.user_id"))
    order_id = Column(Integer, ForeignKey("orders.order_id"))
    trade_id = Column(Integer)
    stock_id = Column(Integer, ForeignKey("stocks.stock_id"))
    data = Column(JSON)
    created_at = Column(TIMESTAMP, server_default=func.now())
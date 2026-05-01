from pydantic import BaseModel, EmailStr
from decimal import Decimal
from datetime import date, datetime
from typing import Optional


# ============ USER SCHEMAS ============

class UserCreate(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    ssn_last_four: str
    date_of_birth: date
    balance: Optional[Decimal] = Decimal("0.00")
    password: str

class UserResponse(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    email: str
    phone: Optional[str]
    date_of_birth: date
    balance: Decimal
    created_at: datetime

    class Config:
        from_attributes = True


# ============ STOCK SCHEMAS ============

class StockCreate(BaseModel):
    ticker: str
    company_name: str

class StockResponse(BaseModel):
    stock_id: int
    ticker: str
    company_name: str
    created_at: datetime

    class Config:
        from_attributes = True


# ============ ORDER SCHEMAS ============

class OrderCreate(BaseModel):
    user_id: int
    stock_id: int
    side: str
    order_type: str
    price: Optional[Decimal] = None
    quantity: int
    time_in_force: Optional[str] = "DAY"

class OrderResponse(BaseModel):
    order_id: int
    user_id: int
    stock_id: int
    side: str
    order_type: str
    price: Optional[Decimal]
    quantity: int
    filled_quantity: int
    status: str
    created_at: datetime
    updated_at: datetime
    time_in_force: str

    class Config:
        from_attributes = True


# ============ TRADE SCHEMAS ============

class TradeResponse(BaseModel):
    trade_id: int
    buy_order_id: int
    sell_order_id: int
    stock_id: int
    quantity: int
    price: Decimal
    executed_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
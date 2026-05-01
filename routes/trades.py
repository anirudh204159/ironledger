from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Trade, Order, Stock, User
from schemas import TradeResponse

router = APIRouter()

@router.get("/", response_model=list[TradeResponse])
def get_all_trades(db: Session = Depends(get_db)):
    return db.query(Trade).all()

@router.get("/user/{user_id}")
def get_user_trades(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    trades = db.query(
        Trade.trade_id,
        Trade.price,
        Trade.quantity,
        (Trade.price * Trade.quantity).label("total_value"),
        Order.side,
        Stock.ticker,
        Trade.executed_at
    ).join(
        Order, 
        (Trade.buy_order_id == Order.order_id) | (Trade.sell_order_id == Order.order_id)
    ).join(
        Stock, Trade.stock_id == Stock.stock_id
    ).filter(
        Order.user_id == user_id
    ).all()

    return [
        {
            "trade_id": t.trade_id,
            "ticker": t.ticker,
            "side": t.side,
            "price": str(t.price),
            "quantity": t.quantity,
            "total_value": str(t.total_value),
            "executed_at": str(t.executed_at)
        }
        for t in trades
    ]

@router.get("/stock/{ticker}")
def get_stock_trades(ticker: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(Stock.ticker == ticker.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    trades = db.query(Trade).filter(
        Trade.stock_id == stock.stock_id
    ).order_by(Trade.executed_at.desc()).all()

    return [
        {
            "trade_id": t.trade_id,
            "price": str(t.price),
            "quantity": t.quantity,
            "executed_at": str(t.executed_at)
        }
        for t in trades
    ]
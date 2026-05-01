from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Order, Stock
from schemas import OrderCreate, OrderResponse
from engine import match_order
from events import log_event
from scheduler import expire_day_orders
from ml.anomaly import score_order

router = APIRouter()

@router.post("/", response_model=OrderResponse)
def place_order(order: OrderCreate, db: Session = Depends(get_db)):
    if order.order_type == "LIMIT" and order.price is None:
        raise HTTPException(status_code=400, detail="Limit orders must have a price")
    
    if order.order_type == "MARKET" and order.price is not None:
        raise HTTPException(status_code=400, detail="Market orders cannot have a price")
    
    # ML Anomaly Detection — score the order
    ml_result = score_order(order.model_dump(), db)
    
    if ml_result["risk_level"] == "HIGH":
        log_event(db, "ORDER_PLACED",
            user_id=order.user_id,
            stock_id=order.stock_id,
            data={
                "flagged": True,
                "suspicion_score": ml_result["suspicion_score"],
                "features": ml_result["features"],
                "side": order.side
            })
        db.commit()
        raise HTTPException(
            status_code=403,
            detail=f"Order flagged as suspicious (score: {ml_result['suspicion_score']}). Under review."
        )

    # Create the order
    new_order = Order(**order.model_dump())
    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    log_event(db, "ORDER_PLACED",
        user_id=new_order.user_id,
        order_id=new_order.order_id,
        stock_id=new_order.stock_id,
        data={
            "side": new_order.side,
            "order_type": new_order.order_type,
            "price": str(new_order.price) if new_order.price else None,
            "quantity": new_order.quantity,
            "suspicion_score": ml_result["suspicion_score"],
            "risk_level": ml_result["risk_level"]
        })
    db.commit()

    trades = match_order(new_order, db)
    db.refresh(new_order)

    return new_order

@router.get("/", response_model=list[OrderResponse])
def get_all_orders(db: Session = Depends(get_db)):
    return db.query(Order).all()

@router.get("/book/{ticker}", response_model=list[dict])
def get_order_book(ticker: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(Stock.ticker == ticker.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    
    orders = db.query(
        Order.side,
        Order.price,
        Order.quantity,
        Order.filled_quantity,
        (Order.quantity - Order.filled_quantity).label("remaining"),
        Order.status
    ).filter(
        Order.stock_id == stock.stock_id,
        Order.status.in_(["OPEN", "PARTIALLY_FILLED"])
    ).order_by(Order.price.desc()).all()

    return [
        {
            "side": o.side,
            "price": str(o.price),
            "quantity": o.quantity,
            "filled_quantity": o.filled_quantity,
            "remaining": o.remaining,
            "status": o.status
        }
        for o in orders
    ]

@router.delete("/{order_id}", response_model=OrderResponse)
def cancel_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status in ["FILLED", "CANCELLED"]:
        raise HTTPException(status_code=400, detail="Cannot cancel a filled or already cancelled order")
    
    log_event(db, "ORDER_CANCELLED",
        user_id=order.user_id,
        order_id=order.order_id,
        stock_id=order.stock_id,
        data={"reason": "USER_CANCELLED"})

    order.status = "CANCELLED"
    db.commit()
    db.refresh(order)
    return order

@router.post("/expire-day-orders")
def run_expiration(db: Session = Depends(get_db)):
    count = expire_day_orders(db)
    return {"message": f"Expired {count} day orders"}
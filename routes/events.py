from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Event

router = APIRouter()

@router.get("/")
def get_all_events(db: Session = Depends(get_db)):
    events = db.query(Event).order_by(Event.created_at.desc()).limit(100).all()
    return [
        {
            "event_id": e.event_id,
            "event_type": e.event_type,
            "user_id": e.user_id,
            "order_id": e.order_id,
            "trade_id": e.trade_id,
            "stock_id": e.stock_id,
            "data": e.data,
            "created_at": str(e.created_at)
        }
        for e in events
    ]

@router.get("/user/{user_id}")
def get_user_events(user_id: int, db: Session = Depends(get_db)):
    events = db.query(Event).filter(
        Event.user_id == user_id
    ).order_by(Event.created_at.desc()).all()
    return [
        {
            "event_id": e.event_id,
            "event_type": e.event_type,
            "order_id": e.order_id,
            "trade_id": e.trade_id,
            "stock_id": e.stock_id,
            "data": e.data,
            "created_at": str(e.created_at)
        }
        for e in events
    ]

@router.get("/order/{order_id}")
def get_order_events(order_id: int, db: Session = Depends(get_db)):
    events = db.query(Event).filter(
        Event.order_id == order_id
    ).order_by(Event.created_at.asc()).all()
    return [
        {
            "event_id": e.event_id,
            "event_type": e.event_type,
            "user_id": e.user_id,
            "trade_id": e.trade_id,
            "data": e.data,
            "created_at": str(e.created_at)
        }
        for e in events
    ]
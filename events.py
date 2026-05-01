from sqlalchemy.orm import Session
from models import Event


def log_event(db: Session, event_type: str, user_id: int = None, 
              order_id: int = None, trade_id: int = None, 
              stock_id: int = None, data: dict = None):
    event = Event(
        event_type=event_type,
        user_id=user_id,
        order_id=order_id,
        trade_id=trade_id,
        stock_id=stock_id,
        data=data
    )
    db.add(event)
from sqlalchemy.orm import Session
from models import Order
from events import log_event
from datetime import datetime


def expire_day_orders(db: Session):
    """
    Cancel all DAY orders that are still open.
    In production this would run at market close (4 PM EST).
    """
    open_day_orders = db.query(Order).filter(
        Order.time_in_force == "DAY",
        Order.status.in_(["OPEN", "PARTIALLY_FILLED"])
    ).all()

    expired_count = 0
    for order in open_day_orders:
        order.status = "CANCELLED"
        log_event(db, "ORDER_CANCELLED",
            user_id=order.user_id,
            order_id=order.order_id,
            stock_id=order.stock_id,
            data={"reason": "DAY_ORDER_EXPIRED"})
        expired_count += 1

    db.commit()
    return expired_count
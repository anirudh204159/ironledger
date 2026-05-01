from sqlalchemy.orm import Session
from fastapi import HTTPException
from models import Order, Trade, User, Holding
from events import log_event


def match_order(new_order: Order, db: Session):
    """
    Core matching engine. Takes a new order and attempts to match it
    against resting orders on the opposite side of the book.
    Handles balance deduction, holdings updates, concurrency control,
    and event sourcing.
    """

    # Step 1: Determine which side to scan
    if new_order.side == "BUY":
        opposite_side = "SELL"
        resting_orders = db.query(Order).filter(
            Order.stock_id == new_order.stock_id,
            Order.side == opposite_side,
            Order.status.in_(["OPEN", "PARTIALLY_FILLED"])
        ).order_by(Order.price.asc()).with_for_update().all()
    else:
        # Validate seller has enough shares
        holding = db.query(Holding).filter(
            Holding.user_id == new_order.user_id,
            Holding.stock_id == new_order.stock_id
        ).with_for_update().first()

        if not holding or holding.quantity < new_order.quantity:
            raise HTTPException(
                status_code=400,
                detail="Insufficient shares to sell"
            )

        opposite_side = "BUY"
        resting_orders = db.query(Order).filter(
            Order.stock_id == new_order.stock_id,
            Order.side == opposite_side,
            Order.status.in_(["OPEN", "PARTIALLY_FILLED"])
        ).order_by(Order.price.desc()).with_for_update().all()

    trades_created = []

    # Step 2: Loop through resting orders and try to match
    for resting in resting_orders:
        remaining = new_order.quantity - new_order.filled_quantity

        if remaining <= 0:
            break

        # Step 3: Check if prices are compatible
        if new_order.order_type == "LIMIT":
            if new_order.side == "BUY" and resting.price > new_order.price:
                break
            if new_order.side == "SELL" and resting.price < new_order.price:
                break

        # Step 4: Determine trade quantity and price
        resting_remaining = resting.quantity - resting.filled_quantity
        trade_quantity = min(remaining, resting_remaining)
        trade_price = resting.price

        # Step 5: Identify buyer and seller
        if new_order.side == "BUY":
            buyer_id = new_order.user_id
            seller_id = resting.user_id
            trade = Trade(
                buy_order_id=new_order.order_id,
                sell_order_id=resting.order_id,
                stock_id=new_order.stock_id,
                quantity=trade_quantity,
                price=trade_price
            )
        else:
            buyer_id = resting.user_id
            seller_id = new_order.user_id
            trade = Trade(
                buy_order_id=resting.order_id,
                sell_order_id=new_order.order_id,
                stock_id=new_order.stock_id,
                quantity=trade_quantity,
                price=trade_price
            )

        # Step 6: Move money
        total_cost = trade_price * trade_quantity
        buyer = db.query(User).filter(User.user_id == buyer_id).first()
        seller = db.query(User).filter(User.user_id == seller_id).first()

        if buyer.balance < total_cost:
            break

        buyer.balance -= total_cost
        seller.balance += total_cost

        # Step 7: Move shares
        buyer_holding = db.query(Holding).filter(
            Holding.user_id == buyer_id,
            Holding.stock_id == new_order.stock_id
        ).first()
        if not buyer_holding:
            buyer_holding = Holding(
                user_id=buyer_id,
                stock_id=new_order.stock_id,
                quantity=0
            )
            db.add(buyer_holding)
            db.flush()
        buyer_holding.quantity += trade_quantity

        seller_holding = db.query(Holding).filter(
            Holding.user_id == seller_id,
            Holding.stock_id == new_order.stock_id
        ).first()
        if seller_holding:
            seller_holding.quantity -= trade_quantity

        db.add(trade)
        db.flush()

        # Step 8: Log events
        log_event(db, "TRADE_EXECUTED",
            user_id=buyer_id,
            order_id=new_order.order_id,
            trade_id=trade.trade_id,
            stock_id=new_order.stock_id,
            data={
                "buyer_id": buyer_id,
                "seller_id": seller_id,
                "quantity": trade_quantity,
                "price": str(trade_price),
                "total_cost": str(total_cost)
            })

        log_event(db, "BALANCE_UPDATED",
            user_id=buyer_id,
            data={
                "change": str(-total_cost),
                "reason": "BUY_TRADE",
                "trade_id": trade.trade_id
            })

        log_event(db, "BALANCE_UPDATED",
            user_id=seller_id,
            data={
                "change": str(total_cost),
                "reason": "SELL_TRADE",
                "trade_id": trade.trade_id
            })

        trades_created.append(trade)

        # Step 9: Update filled quantities
        new_order.filled_quantity += trade_quantity
        resting.filled_quantity += trade_quantity

        # Step 10: Update statuses
        if resting.filled_quantity >= resting.quantity:
            resting.status = "FILLED"
        else:
            resting.status = "PARTIALLY_FILLED"

    # Step 11: Update new order's status
    if new_order.filled_quantity >= new_order.quantity:
        new_order.status = "FILLED"
    elif new_order.filled_quantity > 0:
        new_order.status = "PARTIALLY_FILLED"
    else:
        new_order.status = "OPEN"
    
    # Step 12: Handle time-in-force policies
    if new_order.status != "FILLED":
        if new_order.time_in_force == "IOC":
            # Immediate or Cancel — cancel whatever didn't fill
            new_order.status = "CANCELLED"
            log_event(db, "ORDER_CANCELLED",
                user_id=new_order.user_id,
                order_id=new_order.order_id,
                stock_id=new_order.stock_id,
                data={"reason": "IOC_UNFILLED"})

        elif new_order.time_in_force == "FOK":
            # Fill or Kill — if not fully filled, reverse everything
            if new_order.filled_quantity < new_order.quantity:
                # Reverse all trades from this order
                for trade in trades_created:
                    buyer = db.query(User).filter(User.user_id == trade.buy_order_id).first()
                    seller = db.query(User).filter(User.user_id == trade.sell_order_id).first()
                    # Reversal logic would go here
                new_order.status = "CANCELLED"
                new_order.filled_quantity = 0
                log_event(db, "ORDER_CANCELLED",
                    user_id=new_order.user_id,
                    order_id=new_order.order_id,
                    stock_id=new_order.stock_id,
                    data={"reason": "FOK_NOT_FULLY_FILLED"})
                
                
    db.commit()

    return trades_created
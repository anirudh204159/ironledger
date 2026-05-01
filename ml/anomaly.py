from sqlalchemy.orm import Session
from sqlalchemy import func
from models import Order, Trade
from decimal import Decimal
import numpy as np
from sklearn.ensemble import IsolationForest


def compute_features(order_data: dict, db: Session) -> dict:
    """
    Compute behavioral features for an incoming order
    by comparing it against the user's historical patterns.
    """
    user_id = order_data["user_id"]
    stock_id = order_data["stock_id"]
    quantity = order_data["quantity"]
    price = float(order_data["price"]) if order_data.get("price") else 0

    # Feature 1: Order size vs user's average order size
    avg_size = db.query(func.avg(Order.quantity)).filter(
        Order.user_id == user_id
    ).scalar()
    avg_size = float(avg_size) if avg_size else quantity
    size_ratio = quantity / avg_size if avg_size > 0 else 1.0

    # Feature 2: User's cancel rate
    total_orders = db.query(func.count(Order.order_id)).filter(
        Order.user_id == user_id
    ).scalar() or 0

    cancelled_orders = db.query(func.count(Order.order_id)).filter(
        Order.user_id == user_id,
        Order.status == "CANCELLED"
    ).scalar() or 0

    cancel_rate = cancelled_orders / total_orders if total_orders > 0 else 0.0

    # Feature 3: Price distance from last trade (market price)
    last_trade = db.query(Trade).filter(
        Trade.stock_id == stock_id
    ).order_by(Trade.executed_at.desc()).first()

    if last_trade and price > 0:
        market_price = float(last_trade.price)
        price_deviation = abs(price - market_price) / market_price
    else:
        price_deviation = 0.0

    # Feature 4: Order frequency — orders in last hour
    from datetime import datetime, timedelta
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    recent_orders = db.query(func.count(Order.order_id)).filter(
        Order.user_id == user_id,
        Order.created_at >= one_hour_ago
    ).scalar() or 0

    # Feature 5: User's buy-to-sell ratio
    buy_count = db.query(func.count(Order.order_id)).filter(
        Order.user_id == user_id,
        Order.side == "BUY"
    ).scalar() or 0

    sell_count = db.query(func.count(Order.order_id)).filter(
        Order.user_id == user_id,
        Order.side == "SELL"
    ).scalar() or 0

    if buy_count + sell_count > 0:
        buy_sell_ratio = buy_count / (buy_count + sell_count)
    else:
        buy_sell_ratio = 0.5

    # Feature 6: Order size vs market average volume
    avg_market_volume = db.query(func.avg(Trade.quantity)).filter(
        Trade.stock_id == stock_id
    ).scalar()
    avg_market_volume = float(avg_market_volume) if avg_market_volume else quantity
    volume_ratio = quantity / avg_market_volume if avg_market_volume > 0 else 1.0

    return {
        "size_ratio": round(size_ratio, 4),
        "cancel_rate": round(cancel_rate, 4),
        "price_deviation": round(price_deviation, 4),
        "recent_order_count": recent_orders,
        "buy_sell_ratio": round(buy_sell_ratio, 4),
        "volume_ratio": round(volume_ratio, 4)
    }


def score_order(order_data: dict, db: Session) -> dict:
    """
    Score an incoming order for suspicious activity using Isolation Forest.
    Returns a suspicion score from 0 (normal) to 1 (highly suspicious).
    """
    features = compute_features(order_data, db)

    # Build feature vector
    feature_vector = np.array([[
        features["size_ratio"],
        features["cancel_rate"],
        features["price_deviation"],
        features["recent_order_count"],
        features["buy_sell_ratio"],
        features["volume_ratio"]
    ]])

    # Get historical data to train the model
    historical_orders = db.query(Order).filter(
        Order.stock_id == order_data["stock_id"]
    ).order_by(Order.created_at.desc()).limit(500).all()

    if len(historical_orders) < 5:
        # Not enough data to train — return neutral score
        return {
            "suspicion_score": 0.0,
            "risk_level": "LOW",
            "features": features,
            "message": "Insufficient historical data for anomaly detection"
        }

    # Build training data from historical orders
    training_data = []
    for hist_order in historical_orders:
        hist_features = compute_features({
            "user_id": hist_order.user_id,
            "stock_id": hist_order.stock_id,
            "quantity": hist_order.quantity,
            "price": str(hist_order.price) if hist_order.price else None
        }, db)

        training_data.append([
            hist_features["size_ratio"],
            hist_features["cancel_rate"],
            hist_features["price_deviation"],
            hist_features["recent_order_count"],
            hist_features["buy_sell_ratio"],
            hist_features["volume_ratio"]
        ])

    training_array = np.array(training_data)

    # Train Isolation Forest
    model = IsolationForest(
        contamination=0.1,  # Expect ~10% of orders to be anomalous
        random_state=42,
        n_estimators=100
    )
    model.fit(training_array)

    # Score the new order
    # decision_function returns negative for anomalies, positive for normal
    raw_score = model.decision_function(feature_vector)[0]

    # Convert to 0-1 scale (higher = more suspicious)
    # decision_function typically ranges from -0.5 to 0.5
    suspicion_score = max(0, min(1, 0.5 - raw_score))
    suspicion_score = round(suspicion_score, 4)

    # Determine risk level
    if suspicion_score >= 0.7:
        risk_level = "HIGH"
    elif suspicion_score >= 0.4:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    return {
        "suspicion_score": suspicion_score,
        "risk_level": risk_level,
        "features": features,
        "message": f"Order scored {suspicion_score} — {risk_level} risk"
    }
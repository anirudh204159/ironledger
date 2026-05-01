from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from ml.anomaly import score_order, compute_features

router = APIRouter()

@router.post("/score")
def score_incoming_order(order_data: dict, db: Session = Depends(get_db)):
    """Score an order for suspicious activity before execution."""
    required = ["user_id", "stock_id", "quantity"]
    for field in required:
        if field not in order_data:
            raise HTTPException(status_code=400, detail=f"Missing field: {field}")

    result = score_order(order_data, db)
    return result

@router.get("/features/{user_id}/{stock_id}")
def get_user_features(user_id: int, stock_id: int, db: Session = Depends(get_db)):
    """View the behavioral features for a user on a specific stock."""
    features = compute_features({
        "user_id": user_id,
        "stock_id": stock_id,
        "quantity": 10,
        "price": "150.00"
    }, db)
    return features
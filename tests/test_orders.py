from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "IronLedger API is running"


def test_get_all_stocks():
    response = client.get("/stocks/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_order_book():
    response = client.get("/orders/book/AAPL")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_order_book_invalid_ticker():
    response = client.get("/orders/book/INVALIDTICKER")
    assert response.status_code == 404


def test_place_limit_order_without_price():
    response = client.post("/orders/", json={
        "user_id": 1,
        "stock_id": 1,
        "side": "BUY",
        "order_type": "LIMIT",
        "quantity": 10,
        "time_in_force": "DAY"
    })
    assert response.status_code == 400


def test_place_market_order_with_price():
    response = client.post("/orders/", json={
        "user_id": 1,
        "stock_id": 1,
        "side": "BUY",
        "order_type": "MARKET",
        "price": 150.00,
        "quantity": 10,
        "time_in_force": "DAY"
    })
    assert response.status_code == 400


def test_get_market_summary():
    response = client.get("/analytics/market/AAPL")
    assert response.status_code == 200
    data = response.json()
    assert "ticker" in data
    assert "vwap" in data


def test_get_leaderboard():
    response = client.get("/analytics/leaderboard")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
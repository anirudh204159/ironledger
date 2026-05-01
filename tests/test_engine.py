from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_order_book_shows_only_open_orders():
    response = client.get("/orders/book/AAPL")
    assert response.status_code == 200
    for order in response.json():
        assert order["status"] in ["OPEN", "PARTIALLY_FILLED"]


def test_trades_have_required_fields():
    response = client.get("/trades/")
    assert response.status_code == 200
    for trade in response.json():
        assert "trade_id" in trade
        assert "buy_order_id" in trade
        assert "sell_order_id" in trade
        assert "quantity" in trade
        assert "price" in trade


def test_cancel_nonexistent_order():
    response = client.delete("/orders/99999")
    assert response.status_code == 404


def test_events_endpoint():
    response = client.get("/events/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_user_trades_invalid_user():
    response = client.get("/trades/user/99999")
    assert response.status_code == 404
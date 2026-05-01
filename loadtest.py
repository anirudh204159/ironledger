from locust import HttpUser, task, between
import random


class TradingUser(HttpUser):
    wait_time = between(0.1, 0.5)  # Wait 0.1-0.5 seconds between tasks

    def on_start(self):
        """Register and login when a simulated user starts."""
        # Create a unique user
        self.user_num = random.randint(10000, 99999)
        self.client.post("/users/register", json={
            "first_name": f"LoadTest",
            "last_name": f"User{self.user_num}",
            "email": f"loadtest{self.user_num}@ironledger.com",
            "phone": "3051234567",
            "ssn_last_four": "1234",
            "date_of_birth": "1995-01-15",
            "balance": 1000000.00,
            "password": "testpassword123"
        })

    @task(3)
    def place_limit_buy(self):
        """Place a random limit buy order."""
        price = round(random.uniform(145, 155), 2)
        quantity = random.randint(1, 100)
        self.client.post("/orders/", json={
            "user_id": 1,
            "stock_id": 1,
            "side": "BUY",
            "order_type": "LIMIT",
            "price": price,
            "quantity": quantity,
            "time_in_force": "DAY"
        })

    @task(3)
    def place_limit_sell(self):
        """Place a random limit sell order."""
        price = round(random.uniform(148, 158), 2)
        quantity = random.randint(1, 100)
        self.client.post("/orders/", json={
            "user_id": 2,
            "stock_id": 1,
            "side": "SELL",
            "order_type": "LIMIT",
            "price": price,
            "quantity": quantity,
            "time_in_force": "DAY"
        })

    @task(2)
    def view_order_book(self):
        """View the order book."""
        self.client.get("/orders/book/AAPL")

    @task(1)
    def view_market_summary(self):
        """Check market summary."""
        self.client.get("/analytics/market/AAPL")

    @task(1)
    def view_trades(self):
        """View recent trades."""
        self.client.get("/trades/stock/AAPL")
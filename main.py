from fastapi import FastAPI
from routes import users, stocks, orders, trades, events, analytics
from routes import ml as ml_route


app = FastAPI(
    title="IronLedger",
    description="Real-Time Order Book & Matching Engine",
    version="1.0.0"
)

app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(stocks.router, prefix="/stocks", tags=["Stocks"])
app.include_router(orders.router, prefix="/orders", tags=["Orders"])
app.include_router(trades.router, prefix="/trades", tags=["Trades"])
app.include_router(events.router, prefix="/events", tags=["Events"])
app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
app.include_router(ml_route.router, prefix="/ml", tags=["ML Anomaly Detection"])

@app.get("/")
def root():
    return {"message": "IronLedger API is running"}
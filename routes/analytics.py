from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from database import get_db
from models import Trade, Order, Stock, User, Holding
from decimal import Decimal
import json

router = APIRouter()


# 1. Market Summary — spread, last price, volume, high/low
@router.get("/market/{ticker}")
def get_market_summary(ticker: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(Stock.ticker == ticker.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    # Last trade price
    last_trade = db.query(Trade).filter(
        Trade.stock_id == stock.stock_id
    ).order_by(Trade.executed_at.desc()).first()

    # High, low, total volume
    stats = db.query(
        func.max(Trade.price).label("high"),
        func.min(Trade.price).label("low"),
        func.sum(Trade.quantity).label("total_volume"),
        func.count(Trade.trade_id).label("trade_count"),
        func.sum(Trade.price * Trade.quantity).label("total_value")
    ).filter(Trade.stock_id == stock.stock_id).first()

    # Current spread — best bid and best ask
    best_bid = db.query(func.max(Order.price)).filter(
        Order.stock_id == stock.stock_id,
        Order.side == "BUY",
        Order.status.in_(["OPEN", "PARTIALLY_FILLED"])
    ).scalar()

    best_ask = db.query(func.min(Order.price)).filter(
        Order.stock_id == stock.stock_id,
        Order.side == "SELL",
        Order.status.in_(["OPEN", "PARTIALLY_FILLED"])
    ).scalar()

    # VWAP — Volume Weighted Average Price
    vwap = None
    if stats.total_value and stats.total_volume:
        vwap = round(stats.total_value / stats.total_volume, 2)

    return {
        "ticker": ticker.upper(),
        "last_price": str(last_trade.price) if last_trade else None,
        "high": str(stats.high) if stats.high else None,
        "low": str(stats.low) if stats.low else None,
        "total_volume": stats.total_volume or 0,
        "trade_count": stats.trade_count or 0,
        "vwap": str(vwap) if vwap else None,
        "best_bid": str(best_bid) if best_bid else None,
        "best_ask": str(best_ask) if best_ask else None,
        "spread": str(best_ask - best_bid) if best_bid and best_ask else None
    }


# 2. User Portfolio with P&L
@router.get("/portfolio/{user_id}")
def get_portfolio(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    holdings = db.query(
        Holding.stock_id,
        Holding.quantity,
        Stock.ticker
    ).join(Stock, Holding.stock_id == Stock.stock_id).filter(
        Holding.user_id == user_id,
        Holding.quantity > 0
    ).all()

    portfolio = []
    total_invested = Decimal("0")
    total_current_value = Decimal("0")

    for h in holdings:
        # Calculate average buy price from trades
        buy_data = db.query(
            func.sum(Trade.quantity).label("total_qty"),
            func.sum(Trade.price * Trade.quantity).label("total_cost")
        ).join(Order, Trade.buy_order_id == Order.order_id).filter(
            Order.user_id == user_id,
            Trade.stock_id == h.stock_id
        ).first()

        avg_buy_price = Decimal("0")
        if buy_data.total_qty and buy_data.total_cost:
            avg_buy_price = round(buy_data.total_cost / buy_data.total_qty, 2)

        # Get current price (last trade price)
        last_trade = db.query(Trade).filter(
            Trade.stock_id == h.stock_id
        ).order_by(Trade.executed_at.desc()).first()

        current_price = last_trade.price if last_trade else avg_buy_price
        invested = avg_buy_price * h.quantity
        current_value = current_price * h.quantity
        pnl = current_value - invested
        pnl_percent = round((pnl / invested * 100), 2) if invested > 0 else 0

        total_invested += invested
        total_current_value += current_value

        portfolio.append({
            "ticker": h.ticker,
            "quantity": h.quantity,
            "avg_buy_price": str(avg_buy_price),
            "current_price": str(current_price),
            "invested": str(invested),
            "current_value": str(current_value),
            "pnl": str(pnl),
            "pnl_percent": str(pnl_percent)
        })

    return {
        "user_id": user_id,
        "name": f"{user.first_name} {user.last_name}",
        "cash_balance": str(user.balance),
        "total_invested": str(total_invested),
        "total_current_value": str(total_current_value),
        "total_pnl": str(total_current_value - total_invested),
        "holdings": portfolio
    }


# 3. Leaderboard — top traders by volume
@router.get("/leaderboard")
def get_leaderboard(db: Session = Depends(get_db)):
    # Get trading volume per user
    buy_volume = db.query(
        Order.user_id,
        func.sum(Trade.quantity).label("buy_vol"),
        func.sum(Trade.price * Trade.quantity).label("buy_value")
    ).join(Trade, Trade.buy_order_id == Order.order_id).group_by(
        Order.user_id
    ).subquery()

    sell_volume = db.query(
        Order.user_id,
        func.sum(Trade.quantity).label("sell_vol"),
        func.sum(Trade.price * Trade.quantity).label("sell_value")
    ).join(Trade, Trade.sell_order_id == Order.order_id).group_by(
        Order.user_id
    ).subquery()

    users = db.query(User).all()
    leaderboard = []

    for user in users:
        buy = db.query(buy_volume).filter(
            buy_volume.c.user_id == user.user_id
        ).first()

        sell = db.query(sell_volume).filter(
            sell_volume.c.user_id == user.user_id
        ).first()

        total_vol = (buy.buy_vol if buy else 0) + (sell.sell_vol if sell else 0)
        total_val = (buy.buy_value if buy else 0) + (sell.sell_value if sell else 0)

        if total_vol > 0:
            leaderboard.append({
                "user_id": user.user_id,
                "name": f"{user.first_name} {user.last_name}",
                "total_shares_traded": total_vol,
                "total_value_traded": str(total_val),
                "balance": str(user.balance)
            })

    leaderboard.sort(key=lambda x: x["total_shares_traded"], reverse=True)
    return leaderboard


# 4. Price Chart — Plotly HTML visualization
@router.get("/chart/{ticker}", response_class=HTMLResponse)
def get_price_chart(ticker: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(Stock.ticker == ticker.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    trades = db.query(Trade).filter(
        Trade.stock_id == stock.stock_id
    ).order_by(Trade.executed_at.asc()).all()

    if not trades:
        return "<h3>No trades yet for this stock</h3>"

    times = [str(t.executed_at) for t in trades]
    prices = [float(t.price) for t in trades]
    volumes = [t.quantity for t in trades]

    chart_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <style>
            body {{ font-family: Arial, sans-serif; background: #1a1a2e; color: #eee; margin: 20px; }}
            h1 {{ color: #e94560; }}
            .chart-container {{ margin: 20px 0; }}
        </style>
    </head>
    <body>
        <h1>IronLedger — {ticker.upper()} Analytics</h1>
        
        <div class="chart-container">
            <div id="priceChart"></div>
        </div>
        <div class="chart-container">
            <div id="volumeChart"></div>
        </div>

        <script>
            var times = {json.dumps(times)};
            var prices = {json.dumps(prices)};
            var volumes = {json.dumps(volumes)};

            // Price Chart
            var priceTrace = {{
                x: times,
                y: prices,
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Price',
                line: {{ color: '#e94560', width: 3 }},
                marker: {{ size: 8, color: '#e94560' }}
            }};

            var priceLayout = {{
                title: '{ticker.upper()} Trade Price History',
                paper_bgcolor: '#1a1a2e',
                plot_bgcolor: '#16213e',
                font: {{ color: '#eee' }},
                xaxis: {{ title: 'Time', gridcolor: '#0f3460' }},
                yaxis: {{ title: 'Price (USD)', gridcolor: '#0f3460' }}
            }};

            Plotly.newPlot('priceChart', [priceTrace], priceLayout);

            // Volume Chart
            var volumeTrace = {{
                x: times,
                y: volumes,
                type: 'bar',
                name: 'Volume',
                marker: {{ color: '#0f3460' }}
            }};

            var volumeLayout = {{
                title: '{ticker.upper()} Trade Volume',
                paper_bgcolor: '#1a1a2e',
                plot_bgcolor: '#16213e',
                font: {{ color: '#eee' }},
                xaxis: {{ title: 'Time', gridcolor: '#0f3460' }},
                yaxis: {{ title: 'Shares', gridcolor: '#0f3460' }}
            }};

            Plotly.newPlot('volumeChart', [volumeTrace], volumeLayout);
        </script>
    </body>
    </html>
    """
    return chart_html


# 5. Order Book Depth Chart
@router.get("/depth/{ticker}", response_class=HTMLResponse)
def get_depth_chart(ticker: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(Stock.ticker == ticker.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    # Get all open orders
    bids = db.query(Order.price, 
        func.sum(Order.quantity - Order.filled_quantity).label("total")
    ).filter(
        Order.stock_id == stock.stock_id,
        Order.side == "BUY",
        Order.status.in_(["OPEN", "PARTIALLY_FILLED"])
    ).group_by(Order.price).order_by(Order.price.desc()).all()

    asks = db.query(Order.price,
        func.sum(Order.quantity - Order.filled_quantity).label("total")
    ).filter(
        Order.stock_id == stock.stock_id,
        Order.side == "SELL",
        Order.status.in_(["OPEN", "PARTIALLY_FILLED"])
    ).group_by(Order.price).order_by(Order.price.asc()).all()

    bid_prices = [float(b.price) for b in bids]
    bid_volumes = [int(b.total) for b in bids]
    ask_prices = [float(a.price) for a in asks]
    ask_volumes = [int(a.total) for a in asks]

    chart_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <style>
            body {{ font-family: Arial, sans-serif; background: #1a1a2e; color: #eee; margin: 20px; }}
            h1 {{ color: #e94560; }}
        </style>
    </head>
    <body>
        <h1>IronLedger — {ticker.upper()} Order Book Depth</h1>
        <div id="depthChart"></div>

        <script>
            var bidTrace = {{
                x: {json.dumps(bid_prices)},
                y: {json.dumps(bid_volumes)},
                type: 'bar',
                name: 'Bids (Buyers)',
                marker: {{ color: '#00b894' }}
            }};

            var askTrace = {{
                x: {json.dumps(ask_prices)},
                y: {json.dumps(ask_volumes)},
                type: 'bar',
                name: 'Asks (Sellers)',
                marker: {{ color: '#e94560' }}
            }};

            var layout = {{
                title: '{ticker.upper()} Order Book Depth',
                paper_bgcolor: '#1a1a2e',
                plot_bgcolor: '#16213e',
                font: {{ color: '#eee' }},
                xaxis: {{ title: 'Price (USD)', gridcolor: '#0f3460' }},
                yaxis: {{ title: 'Shares Available', gridcolor: '#0f3460' }},
                barmode: 'group'
            }};

            Plotly.newPlot('depthChart', [bidTrace, askTrace], layout);
        </script>
    </body>
    </html>
    """
    return chart_html
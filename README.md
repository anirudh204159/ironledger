# IronLedger

### Real-Time Order Book & Matching Engine

IronLedger is a high-throughput trading platform backend that simulates how real stock exchanges work. It handles order placement, price-time priority matching, partial fills, balance settlement, and anomaly detection - all through a clean REST API.

This isn't a stock price predictor or a portfolio tracker. This is the **infrastructure that makes trading possible** - the same kind of system that runs inside NYSE, NASDAQ, and every crypto exchange.


## What Can It Do?

- **Place buy and sell orders** with support for limit orders, market orders, and multiple time-in-force policies (DAY, GTC, IOC, FOK)
- **Automatically match orders** using price-time priority - the same algorithm real exchanges use
- **Handle partial fills** - one buy order can match against multiple sellers at different prices
- **Move money and shares** - balances update instantly when trades execute
- **Detect suspicious trading** - ML-powered anomaly detection flags spoofing and wash trading
- **Track everything** - event sourcing records every order, trade, and balance change as an immutable audit log
- **Prevent double-matching** - concurrency control with database-level row locking ensures two buyers can't purchase the same shares
- **Visualize market data** - interactive Plotly charts for price history, volume, and order book depth
- **Authenticate users** - JWT tokens with bcrypt password hashing


## How the Matching Engine Works

This is the core of IronLedger. Here's what happens when you place a buy order:

1. You submit: "Buy 70 shares of AAPL at $155"
2. The engine scans the sell side of the order book, cheapest first
3. It finds Sarah selling 50 shares at $150 - match! Trade executes at $150 (the resting order's price)
4. You still need 20 more shares. Jordan is selling at $152 - match! Trade executes at $152
5. You got all 70 shares across two trades at two different prices
6. Sarah's order is marked FILLED, Jordan's is PARTIALLY_FILLED (he still has shares left)
7. Money moves: your balance decreases, Sarah and Jordan's balances increase
8. Everything is logged as immutable events

The trade always executes at the **resting order's price** (the order that was already in the book), not the incoming order's price. This is called price improvement - you wanted to pay up to $155 but actually paid $150 and $152.


## Tech Stack

| Technology | What It Does |
|-----------|-------------|
| Python 3.12 | Core language |
| FastAPI | REST API framework |
| MySQL | Relational database |
| SQLAlchemy | ORM - maps Python classes to database tables |
| Pydantic | Request/response validation |
| JWT (python-jose) | Token-based authentication |
| bcrypt (passlib) | Password hashing |
| scikit-learn | ML anomaly detection (Isolation Forest) |
| Plotly | Interactive trading charts |
| Pandas | Data analysis |
| Locust | Load testing |
| Docker | Containerization |


## Project Structure

```
ironledger/
├── main.py              # FastAPI app entry point - wires everything together
├── database.py          # MySQL connection, session management, connection pooling
├── models.py            # SQLAlchemy models - Python classes for each database table
├── schemas.py           # Pydantic schemas - what the API accepts and returns
├── auth.py              # JWT authentication - password hashing, token creation, verification
├── engine.py            # The matching engine - order matching, partial fills, balance settlement
├── events.py            # Event sourcing - logs every action as an immutable event
├── scheduler.py         # Order expiration - cancels DAY orders at market close
├── loadtest.py          # Locust load testing script
├── Dockerfile           # Container build instructions
├── docker-compose.yml   # Multi-container setup (API + MySQL)
├── requirements.txt     # Python dependencies
├── ironledger_schema.sql # Complete database schema
│
├── ml/
│   ├── __init__.py
│   └── anomaly.py       # ML anomaly detection - feature computation and Isolation Forest scoring
│
├── routes/
│   ├── __init__.py
│   ├── users.py         # User registration, login, profile
│   ├── stocks.py        # Stock CRUD
│   ├── orders.py        # Place orders, view order book, cancel orders
│   ├── trades.py        # Trade history by user or stock
│   ├── events.py        # Audit log - view all system events
│   ├── analytics.py     # Market summary, portfolio P&L, leaderboard, charts
│   └── ml.py            # ML scoring endpoint
│
└── tests/
    ├── __init__.py
    ├── test_orders.py   # Tests for order and stock endpoints
    ├── test_engine.py   # Tests for matching engine and trade logic
    └── test_auth.py     # Tests for registration, login, and JWT auth
```


## Getting Started

### What You Need

- Python 3.10 or higher
- MySQL 8.0 or higher
- Git

### Step 1 - Clone the Repo

```bash
git clone https://github.com/yourusername/ironledger.git
cd ironledger
```

### Step 2 - Set Up a Virtual Environment

```bash
python -m venv venv
```

Activate it:

```bash
# Windows (PowerShell)
venv\Scripts\activate

# Windows (Command Prompt)
venv\Scripts\activate.bat

# Mac/Linux
source venv/bin/activate
```

If PowerShell gives you an execution policy error, run this first:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### Step 3 - Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 - Set Up the Database

Open MySQL and run:

```sql
CREATE DATABASE ironledger;
```

Then run the schema file to create all tables:

```bash
mysql -u root -p ironledger < ironledger_schema.sql
```

Or copy-paste the contents of `ironledger_schema.sql` into MySQL Workbench and execute it.

### Step 5 - Configure the Database Connection

Open `database.py` and update the connection string with your MySQL password:

```python
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/ironledger")
```

Replace `YOUR_PASSWORD` with your actual MySQL root password.

### Step 6 - Seed Some Test Data

Run these in MySQL to add test users and stocks:

```sql
USE ironledger;

INSERT INTO users (first_name, last_name, email, phone, ssn_last_four, date_of_birth, balance, password_hash)
VALUES 
('Anirudh', 'Shah', 'anirudh@ironledger.com', '3051234567', '4421', '2002-05-15', 50000.00, 'temp'),
('Jordan', 'Belfort', 'jordan@ironledger.com', '2129876543', '7788', '1985-07-09', 250000.00, 'temp'),
('Sarah', 'Chen', 'sarah@ironledger.com', '4153216549', '3312', '1990-11-22', 125000.00, 'temp'),
('Marcus', 'Williams', 'marcus@ironledger.com', '7185559012', '9956', '1988-03-14', 75000.00, 'temp');

INSERT INTO stocks (ticker, company_name)
VALUES
('AAPL', 'Apple Inc.'),
('TSLA', 'Tesla Inc.'),
('MSFT', 'Microsoft Corporation'),
('NVDA', 'NVIDIA Corporation'),
('AMZN', 'Amazon.com Inc.');

INSERT INTO holdings (user_id, stock_id, quantity) VALUES
(2, 1, 200),
(3, 1, 100);
```

### Step 7 - Run the Server

```bash
uvicorn main:app --reload
```

### Step 8 - Open the API Docs

Go to [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) in your browser. You'll see the interactive Swagger UI with all endpoints.


## API Endpoints

### Users
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/users/register` | Register a new user with email and password |
| POST | `/users/login` | Login - returns a JWT token |
| GET | `/users/me` | Get current user (requires token) |
| GET | `/users/` | List all users |
| GET | `/users/{id}` | Get user by ID |

### Stocks
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/stocks/` | Add a new stock |
| GET | `/stocks/` | List all stocks |
| GET | `/stocks/{id}` | Get stock by ID |

### Orders
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/orders/` | Place a new order (triggers matching engine) |
| GET | `/orders/` | List all orders |
| GET | `/orders/book/{ticker}` | View live order book for a stock |
| DELETE | `/orders/{id}` | Cancel an open order |
| POST | `/orders/expire-day-orders` | Expire all open DAY orders |

### Trades
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/trades/` | List all trades |
| GET | `/trades/user/{id}` | User's trade history |
| GET | `/trades/stock/{ticker}` | Stock's trade history |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/analytics/market/{ticker}` | Market summary - last price, VWAP, spread, volume |
| GET | `/analytics/portfolio/{id}` | User portfolio with P&L |
| GET | `/analytics/leaderboard` | Top traders by volume |
| GET | `/analytics/chart/{ticker}` | Interactive price and volume chart |
| GET | `/analytics/depth/{ticker}` | Order book depth visualization |

### Events
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/events/` | View all events (audit log) |
| GET | `/events/user/{id}` | Events for a specific user |
| GET | `/events/order/{id}` | Full lifecycle of an order |

### ML Anomaly Detection
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/ml/score` | Score an order for suspicious activity |
| GET | `/ml/features/{user_id}/{stock_id}` | View behavioral features for a user |


## How to Place a Trade (Quick Example)

**1. Place a sell order:**

```bash
POST /orders/
{
    "user_id": 2,
    "stock_id": 1,
    "side": "SELL",
    "order_type": "LIMIT",
    "price": 150.00,
    "quantity": 50,
    "time_in_force": "GTC"
}
```

**2. Place a buy order that triggers matching:**

```bash
POST /orders/
{
    "user_id": 1,
    "stock_id": 1,
    "side": "BUY",
    "order_type": "LIMIT",
    "price": 155.00,
    "quantity": 50,
    "time_in_force": "DAY"
}
```

**3. Check the results:**

- `GET /trades/` - see the executed trade
- `GET /users/` - see updated balances
- `GET /events/` - see the full audit trail
- `GET /analytics/market/AAPL` - see market summary with VWAP


## Order Types

| Type | Behavior |
|------|----------|
| LIMIT | "Buy/sell at this price or better." Sits in the book until matched or cancelled. |
| MARKET | "Buy/sell right now at whatever price is available." Executes immediately. |

## Time-in-Force Policies

| Policy | Behavior |
|--------|----------|
| DAY | Order expires at market close if not filled |
| GTC | Good Till Cancelled - stays until manually cancelled |
| IOC | Immediate or Cancel - fill what you can, cancel the rest |
| FOK | Fill or Kill - fill the entire order or cancel everything |


## Database Schema

Six tables with proper relationships:

```
users ──────┐
            ├──→ orders ──────→ trades
stocks ─────┘        │              │
                     │              │
                     ↓              ↓
                  holdings       events
```

- **users** - trader accounts with hashed passwords and balances
- **stocks** - tradable securities (AAPL, TSLA, etc.)
- **orders** - buy/sell requests with status tracking
- **trades** - executed matches connecting a buy order and a sell order
- **holdings** - who owns how many shares of what
- **events** - immutable audit log of every system action


## Security

- Passwords are hashed with **bcrypt** (per-user salt, 2^12 cost factor)
- Authentication uses **JWT tokens** with 30-minute expiration
- SSN is stored as last 4 digits only and never exposed in API responses
- Sensitive fields are filtered through Pydantic response schemas
- SQL injection is prevented by SQLAlchemy's parameterized queries


## ML Anomaly Detection

Every incoming order is scored for suspicious activity using an **Isolation Forest** model. The model computes six behavioral features:

1. **Size ratio** - order size vs user's average order size
2. **Cancel rate** - percentage of user's orders that get cancelled
3. **Price deviation** - how far the price is from current market price
4. **Recent order count** - orders placed in the last hour
5. **Buy-sell ratio** - user's tendency to buy vs sell
6. **Volume ratio** - order size vs average market volume

Orders scoring above 0.7 are flagged as HIGH risk and blocked for review.


## Performance

Load tested with **Locust** at 10 concurrent users:

- **6 requests per second**
- **0% error rate**
- **140ms median latency** (GET endpoints)
- **640ms median latency** (POST /orders/ - includes matching engine + ML scoring)

Bottleneck identified: matching engine lock contention under heavy concurrent load due to `SELECT FOR UPDATE` row-level locking.


## Running Tests

```bash
pytest tests/ -v
```

18 tests covering:
- API endpoint validation
- Order book correctness
- Authentication flow (register, login, token verification)
- Error handling (invalid tickers, wrong passwords, missing fields)


## Running Load Tests

Start the server in one terminal:
```bash
uvicorn main:app --reload
```

Run Locust in another terminal:
```bash
locust -f loadtest.py --host=http://127.0.0.1:8000
```

Open [http://localhost:8089](http://localhost:8089) to configure and run the load test.


## Docker (Optional)

If you have Docker installed, you can run everything with one command:

```bash
docker-compose up
```

This starts both the API and MySQL in containers. The database schema is applied automatically on first run.


## What I Learned Building This

- Relational database design with normalized schemas and proper indexing
- Building REST APIs with FastAPI and SQLAlchemy ORM
- Order matching algorithms with price-time priority and partial fills
- Concurrency control with database-level row locking (SELECT FOR UPDATE)
- Event sourcing for complete audit trails
- JWT authentication with bcrypt password hashing
- ML anomaly detection using Isolation Forest for trading pattern analysis
- Load testing and performance benchmarking with Locust
- Docker containerization for reproducible deployments


## Built With

This project was built as a learning exercise to understand how real trading infrastructure works - from the database schema up through the matching engine, authentication, analytics, and ML layers. Every component was designed to solve a real problem that production trading systems face.
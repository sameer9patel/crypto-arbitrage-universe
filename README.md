# Crypto Arbitrage Universe ⚡

> **Production-Grade, Fully Automated Cross-Exchange Crypto Arbitrage Execution Engine**  
> *Built with Python 3.11+, FastAPI (Async), CCXT-Style Unified WebSocket Adapters, TimescaleDB, Redis, and React + TypeScript + Vite.*

---

## ⚠️ CRITICAL QUANTITATIVE REALITY CHECK & RISK WARNING

> **There is NO SUCH THING as "guaranteed profit" in crypto cross-exchange arbitrage.**
>
> In real-world crypto spot markets:
> 1. **Gross spreads are narrow (0.10% – 0.50%):** On liquid pairs like `BTC/USDT` and `ETH/USDT`, pricing differences rarely exceed half a percent.
> 2. **Dual Taker Fees (0.20%) eat the spread:** At retail VIP0 fee tiers (0.10% buy fee on Exchange A + 0.10% sell fee on Exchange B), any gross spread below 0.20% is mathematically an instant loss.
> 3. **Non-linear Orderbook Slippage:** Large order sizes cannot fill at the best ask/bid. You must walk the orderbook depth to calculate **VWAP (Volume-Weighted Average Price)**.
> 4. **HFT & Co-Location Competition:** Institutional quantitative trading desks co-locate inside exchange data centers (AWS `ap-northeast-1` Tokyo for Binance/Bybit, `ap-southeast-1` Singapore for OKX) with sub-millisecond execution and VIP maker fee discounts (-0.005% to 0.02%).
> 5. **Execution Mode Requirement:** This system strictly defaults to **MODE B (Parallel Inventory Arbitrage)** where both exchanges are pre-funded with base and quote assets. *Mode A (Transfer Arbitrage)* is non-viable for rapid spreads because blockchain deposit/withdrawal confirmations take minutes or hours, during which spreads collapse.
> 6. **Paper Trading is Mandatory:** Run this bot in **Paper-Trading Mode for a minimum of 2 continuous weeks** against live orderbook streams to benchmark simulated PnL against real latency before committing live capital.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph MarketDataTier["Market Data Tier (Sub-Millisecond Asyncio)"]
        WS_Binance["Binance WebSocket (L2 Depth @ 100ms)"]
        WS_Bybit["Bybit V5 WebSocket (orderbook.50)"]
        Adapter_Bin["BinanceAdapter (Rate Limit & Skew Sync)"]
        Adapter_Byb["BybitAdapter (Rate Limit & Skew Sync)"]
        MDS["MarketDataService (Book Walk VWAP & Depth)"]
        
        WS_Binance --> Adapter_Bin --> MDS
        WS_Bybit --> Adapter_Byb --> MDS
    end

    subgraph QuantitativeCore["Quantitative Core Engine"]
        SE["SpreadEngine (Net Spread Formula & Filters)"]
        MDS -->|Orderbook Snapshots| SE
        
        subgraph Filters["Opportunity Quality Filters"]
            F1["Staleness < 500ms"]
            F2["Depth >= 3x Size within 0.1%"]
            F3["0.05% Adverse Move Cushion"]
            F4["Net Spread >= 0.15%"]
        end
        SE --- Filters
    end

    subgraph RiskManagement["Risk Management & Circuit Breakers"]
        RS["RiskService"]
        RS_Limits["Hard Limits:
        - Max 2% Equity / Symbol
        - Max 30% Equity / Exchange
        - Max 3% Daily Drawdown (Kill-Switch)
        - Max 20 Open Orders
        - Max 0.30% Slippage Cap"]
        RS_Breaker["Circuit Breaker: 3 Partial Fills = 5m Pause"]
        RS --- RS_Limits
        RS --- RS_Breaker
    end

    subgraph Execution["Atomic Execution Engine"]
        ES["ExecutionService (Mode B Parallel Routing)"]
        SE -->|Executable Opportunity| RS
        RS -->|Approved| ES
        
        subgraph DualLeg["Atomic Simultaneous IOC/FOK Orders"]
            Leg1["Leg 1: Buy Exchange A (IOC Limit)"]
            Leg2["Leg 2: Sell Exchange B (IOC Limit)"]
        end
        ES --> DualLeg
        
        Orphan["Orphan Protection: If Leg 1 fills & Leg 2 fails -> Emergency Market Unwind"]
        DualLeg --> Orphan
    end

    subgraph Persistence["Storage & Streaming"]
        DB[("PostgreSQL + TimescaleDB (Orders, Fills, PnL)")]
        Redis[("Redis (Snapshots & Pub/Sub Queue)")]
        WS_Hub["WebSocket Live Gateway (/ws/live)"]
        ES --> DB
        ES --> WS_Hub
        MDS --> Redis
    end

    subgraph Client["Real-time Dashboard"]
        UI["React + TypeScript + Vite Live Dashboard"]
        WS_Hub -->|Zero-Polling Streaming| UI
    end
```

---

## 📐 The Quantitative Arbitrage Net Spread Formula

Every spread calculation walks the live L2 orderbook up to the requested volume `qty` and computes:

$$\text{gross\_spread} = \frac{\text{sell\_vwap}_B - \text{buy\_vwap}_A}{\text{buy\_vwap}_A}$$

$$\text{net\_spread} = \text{gross\_spread} - \text{taker\_fee}_A - \text{taker\_fee}_B - \text{slippage}_A(\text{qty}) - \text{slippage}_B(\text{qty}) - \frac{\text{withdrawal\_fee}}{\text{qty}} - \text{fx\_cost}$$

### Crucial Opportunity Quality Filters
- **No Last-Traded Price:** Only orderbook top-of-book and depth VWAP.
- **Liquidity Depth Ratio:** Depth within $0.1\%$ of mid-price must exceed **$3\times$** the intended trade volume.
- **Staleness Filter:** Any orderbook older than **500ms** is instantly discarded.
- **Adverse Move Flip Test:** If an adverse price shift of **$0.05\%$** would turn the net spread negative, the opportunity is rejected.
- **Execution Threshold:** Minimum net spread of **$+0.15\%$** after all fees and slippage.

---

## 🛡️ Risk Management & Safety Controls

| Risk Parameter | Hard Limit | Enforcement Action |
| :--- | :--- | :--- |
| **Emergency Kill-Switch** | Manual / Automated | Instantly cancels all open orders and blocks new trades. |
| **Max Daily Loss** | **$3.0\%$ of total equity** | Automatically trips full kill-switch. Reset requires **2FA TOTP**. |
| **Max Symbol Position** | **$2.0\%$ of equity** | Pre-trade risk check rejects excess position sizes. |
| **Max Exchange Exposure** | **$30.0\%$ of equity** | Prevents concentrated custodial counterparty risk. |
| **Max Concurrent Orders** | **20 open orders** | Throttles active order dispatch. |
| **Max Slippage Tolerance** | **$0.30\%$** | Aborts execution if book walk would slip beyond limit. |
| **Reserved Fee Buffer** | **$10.0\%$ balance** | 10% of each asset's balance is untouched and reserved for fees. |
| **Circuit Breakers** | **3 consecutive partials** | Pauses that symbol for **5 minutes** to prevent adverse fills. |
| **Ledger Reconciliation** | **Every 30 seconds** | Halts trading if internal ledger vs exchange balance drift **$> 1\%$**. |
| **API Permission Boundary** | **Read + Spot Trade ONLY** | **NEVER enable withdrawal permissions** on exchange API keys. |

---

## 📁 Repository Structure

```
CRYPTO ARBITRAGE UNIVERSE/
├── backend/
│   ├── app/
│   │   ├── adapters/          # Unified Exchange Adapters
│   │   │   ├── base.py            # ExchangeAdapter ABC, OrderBook, Ticker, FeeSchedule
│   │   │   ├── binance_adapter.py # Binance REST + WebSocket (Rate limit & Clock skew sync)
│   │   │   ├── bybit_adapter.py   # Bybit V5 REST + WebSocket (Depth 50 streams)
│   │   │   └── symbol_mapper.py   # Canonical pair normalizer (BTC/USDT <-> BTCUSDT)
│   │   ├── core/              # Security, Database & Config
│   │   │   ├── config.py          # Pydantic Settings & default risk parameters
│   │   │   ├── security.py        # AES-256-GCM encryption at rest, 2FA TOTP, JWT
│   │   │   ├── models.py          # SQLAlchemy PostgreSQL/TimescaleDB models
│   │   │   ├── database.py        # Async engine & sessionmaker
│   │   │   └── logging_config.py  # Structured logging with credential redaction
│   │   ├── services/          # Core Quantitative Services
│   │   │   ├── market_data_service.py # WebSocket manager, VWAP & depth calculation
│   │   │   ├── spread_engine.py       # Net spread detection, adverse move checks
│   │   │   ├── execution_service.py   # Mode B atomic dual-leg execution & orphan hedging
│   │   │   ├── risk_service.py        # Hard limits, circuit breakers & kill-switch
│   │   │   ├── balance_service.py     # Multi-exchange balances, skew, 30s reconciliation
│   │   │   ├── paper_trading.py       # Live orderbook simulation engine
│   │   │   ├── backtest_engine.py     # Historical orderbook replay & Sharpe evaluation
│   │   │   └── event_bus.py           # Async in-memory & Redis event bus
│   │   ├── api/               # FastAPI Web & WebSocket Gateway
│   │   │   ├── main.py            # FastAPI entrypoint, CORS, Prometheus metrics
│   │   │   ├── routes/            # REST API (auth, spreads, orders, risk, balances, backtest)
│   │   │   └── ws/hub.py          # WebSocket Hub broadcasting live ticks
│   │   └── tasks/             # Celery background tasks (reconciliation, snapshot archiver)
│   ├── tests/                 # Comprehensive Pytest Suite (17 Unit & Integration tests)
│   └── requirements.txt       # Python dependencies
├── frontend/                  # React + TypeScript + Vite Dashboard
│   ├── src/
│   │   ├── components/        # SpreadsTable, OrderBookDepth, RiskDashboard, Header, etc.
│   │   ├── hooks/             # useWebSocket real-time streaming hook
│   │   ├── services/          # REST API client
│   │   ├── types/             # TypeScript interfaces
│   │   └── App.tsx            # Live quantitative dashboard layout
│   └── package.json           # Frontend dependencies
├── deploy/                    # Deployment Infrastructure
│   ├── docker-compose.yml     # Multi-container dev & prod orchestration
│   ├── Dockerfile.backend     # Python 3.11 optimized multi-stage container
│   ├── Dockerfile.frontend    # Node build + Nginx alpine container
│   ├── nginx.conf             # Production reverse proxy (REST + WS)
│   ├── prometheus/            # Prometheus metrics configuration
│   └── k8s/                   # Production Kubernetes manifests (Deployments, StatefulSets)
├── .env.example               # Safe environment variable template
└── README.md                  # System manual and quantitative documentation
```

---

## 🚀 Quickstart & Setup Guide

### Option 1: Local Development (Fastest)

#### 1. Backend Setup
```bash
# Navigate to backend and create virtual environment
cd backend
python -m venv .venv

# Activate virtualenv (Windows PowerShell)
.\.venv\Scripts\Activate.ps1
# (Linux/macOS: source .venv/bin/activate)

# Install requirements
pip install -r requirements.txt

# Run backend server
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
```
The FastAPI backend will start at `http://localhost:8000`.  
- Interactive API Swagger Docs: `http://localhost:8000/docs`
- Prometheus Metrics: `http://localhost:8000/metrics`
- System Health: `http://localhost:8000/health`

#### 2. Frontend Setup
```bash
# In a new terminal, navigate to frontend
cd frontend
npm install
npm run dev
```
The live dashboard will launch at `http://localhost:5173`.

---

### Option 2: Docker Compose (Full Production Stack)

Run the entire cluster (FastAPI, React Dashboard, TimescaleDB, Redis, Prometheus, Grafana) with one command:

```bash
Copy-Item .env.example .env
# Replace all replace-with-* values in .env with unique secrets before running.
docker-compose -f deploy/docker-compose.yml up --build -d
```

- **Trading Dashboard:** `http://localhost` (Port 80)
- **FastAPI REST & WebSocket:** `http://localhost:8000`
- **Prometheus Scraper:** `http://localhost:9090`
- **Grafana Monitoring:** `http://localhost:3000` (User: `admin`, use `GRAFANA_ADMIN_PASSWORD` from `.env`)

---

## 🧪 Running the Verification Test Suite

The test suite covers net spread mathematics, slippage, orderbook depth walking, rate limiters, security encryption, risk circuit breakers, and orphan leg hedging:

```bash
backend/.venv/Scripts/pytest.exe backend/tests/ -v
```

**Results:**
```
backend/tests/test_adapters.py::test_symbol_mapper PASSED                [  5%]
backend/tests/test_adapters.py::test_rate_limit_tracker PASSED           [ 11%]
backend/tests/test_adapters.py::test_aes_256_gcm_vault_encryption PASSED [ 17%]
backend/tests/test_adapters.py::test_sensitive_log_redaction PASSED      [ 23%]
backend/tests/test_execution.py::test_atomic_execution_clean_fill PASSED [ 29%]
backend/tests/test_execution.py::test_orphan_leg_emergency_hedge PASSED  [ 35%]
backend/tests/test_risk_service.py::test_risk_slippage_tolerance PASSED  [ 41%]
backend/tests/test_risk_service.py::test_risk_max_position_per_symbol PASSED [ 47%]
backend/tests/test_risk_service.py::test_risk_max_open_orders PASSED     [ 52%]
backend/tests/test_risk_service.py::test_circuit_breaker_on_three_partial_fills PASSED [ 58%]
backend/tests/test_risk_service.py::test_max_daily_loss_triggers_kill_switch PASSED [ 64%]
backend/tests/test_risk_service.py::test_totp_kill_switch_reset PASSED   [ 70%]
backend/tests/test_spread_engine.py::test_compute_vwap PASSED            [ 76%]
backend/tests/test_spread_engine.py::test_net_spread_profitable_opportunity PASSED [ 82%]
backend/tests/test_spread_engine.py::test_spread_rejected_when_gross_spread_eaten_by_fees PASSED [ 88%]
backend/tests/test_spread_engine.py::test_orderbook_staleness_filter PASSED [ 94%]
backend/tests/test_spread_engine.py::test_depth_filter_insufficient_liquidity PASSED [100%]

======================== 17 passed in 0.21s ========================
```

---

## 🔐 2-Factor Authentication (TOTP) Setup

For maximum risk safety, resetting the emergency kill-switch requires a 6-digit TOTP code:
- Set a unique `ADMIN_TOTP_SECRET` in `.env` and add it to Google Authenticator, Authy, or 1Password.
- When the kill switch is tripped, enter the generated 6-digit code in the UI modal to safely resume execution.

---

## 📜 Disclaimer
This software is provided for educational and research purposes in quantitative trading systems engineering. Crypto trading involves substantial risk of financial loss. Never risk capital you cannot afford to lose. The developers do not guarantee profits of any kind.

"""
Crypto Arbitrage Universe - FastAPI Gateway & WebSocket Server
Production-grade asynchronous crypto arbitrage API.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Counter, Gauge

from app.core.config import settings
from app.core.logging_config import setup_logging, logger
from app.core.database import init_db
from app.services.event_bus import event_bus
from app.services.market_data_service import market_data_service
from app.services.spread_engine import spread_engine
from app.services.risk_service import risk_service
from app.services.balance_service import balance_service
from app.services.execution_service import execution_service
from app.services.journal_service import journal_service
from app.api.ws.hub import ws_hub

# Routers
from app.api.routes.auth import router as auth_router
from app.api.routes.spreads import router as spreads_router
from app.api.routes.orders import router as orders_router
from app.api.routes.risk import router as risk_router
from app.api.routes.balances import router as balances_router
from app.api.routes.backtest import router as backtest_router
from app.api.routes.journal import router as journal_router
from app.api.routes.api_keys import router as api_keys_router

# Prometheus metrics
METRIC_OPPORTUNITIES_DETECTED = Counter(
    "arbitrage_opportunities_detected_total", "Total arbitrage opportunities detected"
)
METRIC_TRADES_EXECUTED = Counter(
    "arbitrage_trades_executed_total", "Total arbitrage trades executed", ["symbol", "status"]
)
METRIC_DAILY_PNL = Gauge(
    "arbitrage_daily_pnl_usd", "Cumulative daily net PnL in USD"
)
METRIC_KILL_SWITCH_STATUS = Gauge(
    "arbitrage_kill_switch_active", "Emergency kill switch status (1=active, 0=normal)"
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup sequence
    setup_logging()
    logger.info("Starting Crypto Arbitrage Universe Backend Services...")

    # 1. Database
    await init_db()

    # 2. Event Bus & Redis
    await event_bus.initialize()

    # 3. Market Data (Exchange Adapters & WebSockets)
    await market_data_service.initialize()

    # 4. Spread Engine
    await spread_engine.initialize()

    # 5. Balance & Reconciliation Engine
    await balance_service.initialize()

    # 6. Execution Service
    await execution_service.initialize()

    # 7. Journal & Daily Ledger Service
    await journal_service.initialize()

    # 8. WebSocket Hub listeners
    await ws_hub.start_event_listeners()

    logger.info("All engine services online and operating.")
    yield

    # Shutdown sequence
    logger.info("Gracefully terminating all services...")
    await spread_engine.close()
    await market_data_service.close()
    await balance_service.close()
    await event_bus.close()
    logger.info("Shutdown complete.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Production-grade, fully automated cross-exchange crypto arbitrage execution engine.",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict to dashboard origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount REST API Routers
api_v1_prefix = settings.API_V1_STR
app.include_router(auth_router, prefix=api_v1_prefix)
app.include_router(spreads_router, prefix=api_v1_prefix)
app.include_router(orders_router, prefix=api_v1_prefix)
app.include_router(risk_router, prefix=api_v1_prefix)
app.include_router(balances_router, prefix=api_v1_prefix)
app.include_router(backtest_router, prefix=api_v1_prefix)
app.include_router(journal_router, prefix=api_v1_prefix)
app.include_router(api_keys_router, prefix=f"{api_v1_prefix}/keys", tags=["API Keys"])

@app.websocket("/ws/live")
async def websocket_live_endpoint(websocket: WebSocket):
    """
    Persistent WebSocket feed streaming live orderbooks, net spreads,
    real-time fills, inventory skew, and risk kill-switch state.
    """
    await ws_hub.connect(websocket)
    try:
        while True:
            # Keep connection alive & handle incoming pings or client subscriptions
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_hub.disconnect(websocket)
    except Exception as e:
        logger.debug(f"WS error: {e}")
        ws_hub.disconnect(websocket)

@app.get("/health", tags=["System"])
async def health_check():
    """System health check and mode indicator"""
    return {
        "status": "HEALTHY",
        "mode": "PAPER_TRADING" if settings.PAPER_TRADING else "LIVE_EXECUTION",
        "kill_switch_active": risk_service.kill_switch_active,
        "symbols_tracked": len(settings.DEFAULT_SYMBOLS),
        "adapters_connected": list(market_data_service.adapters.keys())
    }

@app.get("/metrics", tags=["Monitoring"])
async def prometheus_metrics():
    """Prometheus metrics scrape endpoint"""
    METRIC_DAILY_PNL.set(risk_service.daily_pnl_usd)
    METRIC_KILL_SWITCH_STATUS.set(1 if risk_service.kill_switch_active else 0)
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)

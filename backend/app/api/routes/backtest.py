"""
Backtesting API Routes
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
import time
from app.adapters.base import OrderBook
from app.services.backtest_engine import backtest_engine, BacktestReport

router = APIRouter(prefix="/backtest", tags=["Backtesting"])

class BacktestRequest(BaseModel):
    symbol: str = "BTC/USDT"
    trade_size_usd: float = 500.0
    initial_capital: float = 10_000.0
    latency_ms: float = 35.0
    num_snapshots: int = 100

@router.post("/run")
async def run_backtest(req: BacktestRequest):
    """
    Executes historical replay backtest over synthesized or recorded snapshots
    with realistic VWAP fills, latency decay, and fee schedules.
    """
    base_price = 67000.0 if "BTC" in req.symbol else 3500.0
    import random

    # Generate sequence of realistic orderbook snapshots
    snapshots = []
    current_mid = base_price

    for i in range(req.num_snapshots):
        # Brownian random walk for mid
        step = random.uniform(-0.001, 0.001) * current_mid
        current_mid += step

        # Introduce realistic occasional cross-exchange spread divergence
        spread_bias = random.gauss(0.0, 0.0015) # some opportunities > 0.15%
        mid_binance = current_mid
        mid_bybit = current_mid * (1.0 + spread_bias)

        book_binance = OrderBook(
            symbol=req.symbol, exchange="binance",
            bids=[(round(mid_binance * (1.0 - 0.0003 - j * 0.0001), 2), 1.0 + j * 0.5) for j in range(20)],
            asks=[(round(mid_binance * (1.0 + 0.0003 + j * 0.0001), 2), 1.0 + j * 0.5) for j in range(20)],
            timestamp_ns=time.time_ns() - (req.num_snapshots - i) * 100_000_000
        )
        book_bybit = OrderBook(
            symbol=req.symbol, exchange="bybit",
            bids=[(round(mid_bybit * (1.0 - 0.0003 - j * 0.0001), 2), 1.0 + j * 0.5) for j in range(20)],
            asks=[(round(mid_bybit * (1.0 + 0.0003 + j * 0.0001), 2), 1.0 + j * 0.5) for j in range(20)],
            timestamp_ns=time.time_ns() - (req.num_snapshots - i) * 100_000_000
        )
        snapshots.append({"binance": book_binance, "bybit": book_bybit})

    engine = backtest_engine
    engine.simulated_latency_ms = req.latency_ms
    report = engine.run_replay(
        symbol=req.symbol,
        historical_snapshots=snapshots,
        target_usd_size=req.trade_size_usd,
        initial_capital=req.initial_capital
    )

    from dataclasses import asdict
    return asdict(report)

import pytest
import time
import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.adapters.base import OrderBook, FeeSchedule
from app.services.risk_service import risk_service
from app.services.balance_service import balance_service

@pytest.fixture(autouse=True)
def reset_services():
    """Reset singletons before each test"""
    risk_service.kill_switch_active = False
    risk_service.kill_switch_reason = None
    risk_service.daily_pnl_usd = 0.0
    risk_service.open_orders_count = 0
    risk_service.exchange_exposure_usd = {"binance": 1000.0, "bybit": 1000.0}
    risk_service.circuit_breakers.clear()
    risk_service.consecutive_partial_fills.clear()

@pytest.fixture
def sample_fee_schedule():
    return FeeSchedule(
        symbol="BTC/USDT",
        maker_fee_rate=0.0010, # 0.10%
        taker_fee_rate=0.0010, # 0.10%
        withdrawal_fee=0.0005,
        min_notional=5.0,
        price_precision=2,
        qty_precision=4,
        min_qty=0.0001,
        max_qty=100.0
    )

@pytest.fixture
def sample_deep_orderbooks():
    """Generates two orderbooks with executable net spread"""
    now_ns = time.time_ns()
    # Binance Ask: 67,000 | Bybit Bid: 67,350 -> Gross = +0.522%
    # Depth within 0.1% of mid (~67.0) is large
    binance_book = OrderBook(
        symbol="BTC/USDT",
        exchange="binance",
        bids=[(66980.0, 5.0), (66970.0, 10.0), (66960.0, 15.0)],
        asks=[(67000.0, 5.0), (67010.0, 10.0), (67020.0, 15.0)],
        timestamp_ns=now_ns,
        last_update_id=1001
    )

    bybit_book = OrderBook(
        symbol="BTC/USDT",
        exchange="bybit",
        bids=[(67350.0, 5.0), (67340.0, 10.0), (67330.0, 15.0)],
        asks=[(67370.0, 5.0), (67380.0, 10.0), (67390.0, 15.0)],
        timestamp_ns=now_ns,
        last_update_id=1002
    )

    return binance_book, bybit_book

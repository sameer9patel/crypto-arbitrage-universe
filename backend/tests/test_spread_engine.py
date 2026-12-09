import pytest
import time
from app.services.spread_engine import spread_engine
from app.services.market_data_service import market_data_service
from app.adapters.base import OrderBook

def test_compute_vwap():
    # Asks: 5 BTC @ $67,000, 5 BTC @ $67,100
    levels = [(67000.0, 5.0), (67100.0, 5.0)]

    # Exact 2 BTC fill -> should be $67,000
    vwap, filled = market_data_service.compute_vwap(levels, 2.0)
    assert filled == 2.0
    assert vwap == 67000.0

    # 10 BTC fill -> 5*67000 + 5*67100 = $670,500 / 10 = $67,050
    vwap, filled = market_data_service.compute_vwap(levels, 10.0)
    assert filled == 10.0
    assert vwap == 67050.0

def test_net_spread_profitable_opportunity(sample_deep_orderbooks, sample_fee_schedule):
    binance_book, bybit_book = sample_deep_orderbooks

    # Target 0.05 BTC (around $3,350)
    opp = spread_engine.compute_spread(
        symbol="BTC/USDT",
        buy_exchange="binance",
        sell_exchange="bybit",
        buy_book=binance_book,
        sell_book=bybit_book,
        target_qty=0.05,
        fee_schedule_buy=sample_fee_schedule,
        fee_schedule_sell=sample_fee_schedule,
        is_mode_b_inventory=True
    )

    # Gross spread: (67350 - 67000) / 67000 = 350 / 67000 = +0.5224%
    assert opp.gross_spread_pct > 0.50
    # Fees: 0.10% + 0.10% = 0.20%
    assert opp.fee_buy_pct == 0.10
    assert opp.fee_sell_pct == 0.10
    # Net spread should be gross (0.52%) - fees (0.20%) - slippage (~0%) = ~0.32% > 0.15%
    assert opp.net_spread_pct > 0.15
    assert opp.executable is True
    assert opp.rejection_reason is None

def test_spread_rejected_when_gross_spread_eaten_by_fees(sample_fee_schedule):
    # Binance ask: 67,000 | Bybit bid: 67,080
    # Gross spread = 80 / 67000 = 0.119%
    # With 0.20% dual taker fees, net spread is -0.081% (negative!)
    now_ns = time.time_ns()
    book_a = OrderBook("BTC/USDT", "binance", bids=[(66950.0, 10.0)], asks=[(67000.0, 10.0)], timestamp_ns=now_ns)
    book_b = OrderBook("BTC/USDT", "bybit", bids=[(67080.0, 10.0)], asks=[(67120.0, 10.0)], timestamp_ns=now_ns)

    opp = spread_engine.compute_spread(
        symbol="BTC/USDT",
        buy_exchange="binance",
        sell_exchange="bybit",
        buy_book=book_a,
        sell_book=book_b,
        target_qty=0.1,
        fee_schedule_buy=sample_fee_schedule,
        fee_schedule_sell=sample_fee_schedule
    )

    assert opp.gross_spread_pct > 0.10 # Gross is positive
    assert opp.net_spread_pct < 0.0 # But net spread is NEGATIVE
    assert opp.executable is False
    assert ("below minimum threshold" in opp.rejection_reason or "adverse move" in opp.rejection_reason)

def test_orderbook_staleness_filter(sample_fee_schedule):
    # Orderbook timestamp 800ms old (> 500ms limit)
    stale_time_ns = time.time_ns() - 800_000_000 # 800ms ago
    fresh_time_ns = time.time_ns()

    stale_book = OrderBook("BTC/USDT", "binance", bids=[(66900.0, 10.0)], asks=[(67000.0, 10.0)], timestamp_ns=stale_time_ns)
    fresh_book = OrderBook("BTC/USDT", "bybit", bids=[(67500.0, 10.0)], asks=[(67600.0, 10.0)], timestamp_ns=fresh_time_ns)

    opp = spread_engine.compute_spread(
        symbol="BTC/USDT",
        buy_exchange="binance",
        sell_exchange="bybit",
        buy_book=stale_book,
        sell_book=fresh_book,
        target_qty=0.1,
        fee_schedule_buy=sample_fee_schedule,
        fee_schedule_sell=sample_fee_schedule
    )

    assert opp.executable is False
    assert "Stale orderbook" in opp.rejection_reason

def test_depth_filter_insufficient_liquidity(sample_fee_schedule):
    # Order size: 5 BTC. Depth within 0.1% must be >= 3x (15 BTC).
    # Provide only 1 BTC depth
    now_ns = time.time_ns()
    thin_book_a = OrderBook("BTC/USDT", "binance", bids=[(66900.0, 1.0)], asks=[(67000.0, 1.0)], timestamp_ns=now_ns)
    deep_book_b = OrderBook("BTC/USDT", "bybit", bids=[(67500.0, 20.0)], asks=[(67600.0, 20.0)], timestamp_ns=now_ns)

    opp = spread_engine.compute_spread(
        symbol="BTC/USDT",
        buy_exchange="binance",
        sell_exchange="bybit",
        buy_book=thin_book_a,
        sell_book=deep_book_b,
        target_qty=5.0,
        fee_schedule_buy=sample_fee_schedule,
        fee_schedule_sell=sample_fee_schedule
    )

    assert opp.executable is False
    assert "Insufficient depth" in opp.rejection_reason

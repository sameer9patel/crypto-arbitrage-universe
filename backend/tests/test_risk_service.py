import pytest
import time
import pyotp
from app.services.risk_service import risk_service
from app.core.config import settings

def test_risk_slippage_tolerance():
    # Max tolerance is 0.30%. Test 0.45% slippage -> must reject
    allowed, reason = risk_service.check_pre_trade_risk(
        symbol="BTC/USDT",
        buy_exchange="binance",
        sell_exchange="bybit",
        trade_usd_size=500.0,
        estimated_slippage_pct=0.45
    )
    assert allowed is False
    assert "exceeds max tolerance" in reason

def test_risk_max_position_per_symbol():
    # Equity: $100,000. Max per symbol = 2% = $2,000
    # Attempt $2,500 trade
    allowed, reason = risk_service.check_pre_trade_risk(
        symbol="BTC/USDT",
        buy_exchange="binance",
        sell_exchange="bybit",
        trade_usd_size=2500.0,
        estimated_slippage_pct=0.05
    )
    assert allowed is False
    assert "Symbol exposure cap exceeded" in reason

def test_risk_max_open_orders():
    risk_service.open_orders_count = 20
    allowed, reason = risk_service.check_pre_trade_risk(
        symbol="BTC/USDT",
        buy_exchange="binance",
        sell_exchange="bybit",
        trade_usd_size=500.0,
        estimated_slippage_pct=0.05
    )
    assert allowed is False
    assert "Open orders limit reached" in reason

def test_circuit_breakers_disabled():
    sym = "SOL/USDT"
    # Even after multiple partial fills, symbol is not paused
    risk_service.record_partial_fill(sym)
    risk_service.record_partial_fill(sym)
    risk_service.record_partial_fill(sym)
    paused, remaining = risk_service.is_symbol_paused(sym)
    assert paused is False
    assert remaining == 0.0

def test_max_daily_loss_triggers_kill_switch():
    # Equity = $100,000. 3% loss = -$3,000
    risk_service.record_pnl(-3100.0)
    assert risk_service.kill_switch_active is True
    assert "Max daily loss exceeded" in risk_service.kill_switch_reason

    # Pre-trade check must now block all trades
    allowed, reason = risk_service.check_pre_trade_risk(
        symbol="ETH/USDT",
        buy_exchange="binance",
        sell_exchange="bybit",
        trade_usd_size=100.0,
        estimated_slippage_pct=0.01
    )
    assert allowed is False
    assert "Kill-switch ACTIVE" in reason

def test_totp_kill_switch_reset():
    risk_service.trigger_kill_switch("Manual test halt")
    assert risk_service.kill_switch_active is True

    # Attempt reset with wrong code
    success, msg = risk_service.reset_kill_switch("000000")
    assert success is False
    assert risk_service.kill_switch_active is True

    # Reset with valid TOTP generated from secret
    valid_code = pyotp.TOTP(settings.ADMIN_TOTP_SECRET).now()
    success, msg = risk_service.reset_kill_switch(valid_code)
    assert success is True
    assert risk_service.kill_switch_active is False

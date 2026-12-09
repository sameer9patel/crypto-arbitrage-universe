import pytest
import asyncio
from app.services.execution_service import execution_service
from app.adapters.base import Order, OrderBook, OrderSide, OrderType, OrderStatus
from app.core.database import init_db

@pytest.mark.asyncio
async def test_atomic_execution_clean_fill():
    await init_db()
    execution_service.paper_mode = True

    # Seed orderbooks in market_data_service so paper engine can fill against depth
    import time
    from app.services.market_data_service import market_data_service
    now_ns = time.time_ns()
    market_data_service.orderbooks["binance"] = {
        "BTC/USDT": OrderBook("BTC/USDT", "binance", bids=[(66950.0, 5.0)], asks=[(67000.0, 5.0)], timestamp_ns=now_ns)
    }
    market_data_service.orderbooks["bybit"] = {
        "BTC/USDT": OrderBook("BTC/USDT", "bybit", bids=[(67200.0, 5.0)], asks=[(67250.0, 5.0)], timestamp_ns=now_ns)
    }

    opp = {
        "symbol": "BTC/USDT",
        "buy_exchange": "binance",
        "sell_exchange": "bybit",
        "target_qty": 0.01,
        "buy_vwap": 67000.0,
        "sell_vwap": 67200.0,
        "slippage_buy_pct": 0.01,
        "slippage_sell_pct": 0.01,
        "executable": True
    }

    result = await execution_service.execute_opportunity(opp)
    assert result["status"] == "SUCCESS"
    assert result["symbol"] == "BTC/USDT"
    assert result["net_pnl"] > 0
    assert result["latency_ms"] > 0

@pytest.mark.asyncio
async def test_orphan_leg_emergency_hedge():
    await init_db()
    trade_pair_id = "test_orphan_pair_123"

    # Simulate: Buy filled, Sell rejected
    order_buy = Order(
        order_id="buy_1", client_order_id="c_buy_1", exchange="binance",
        symbol="ETH/USDT", side=OrderSide.BUY, order_type=OrderType.LIMIT_IOC,
        price=3500.0, quantity=1.0, filled_quantity=1.0, status=OrderStatus.FILLED,
        fee=3.50, latency_ms=25.0
    )
    order_sell = Order(
        order_id="sell_1", client_order_id="c_sell_1", exchange="bybit",
        symbol="ETH/USDT", side=OrderSide.SELL, order_type=OrderType.LIMIT_IOC,
        price=3520.0, quantity=1.0, filled_quantity=0.0, status=OrderStatus.REJECTED,
        fee=0.0, latency_ms=25.0
    )

    result = await execution_service._handle_two_leg_outcome(
        trade_pair_id=trade_pair_id,
        symbol="ETH/USDT",
        buy_ex="binance",
        sell_ex="bybit",
        qty=1.0,
        order_buy=order_buy,
        order_sell=order_sell,
        latency_ms=30.0
    )

    assert result["status"] == "ORPHAN_HEDGED"
    assert result["symbol"] == "ETH/USDT"
    assert execution_service.orphaned_legs_count > 0


@pytest.mark.asyncio
async def test_trading_mode_switch():
    from httpx import AsyncClient, ASGITransport
    from app.api.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Check default mode
        resp = await client.get("/api/v1/orders/mode")
        assert resp.status_code == 200
        assert "auto_mode" in resp.json()

        # Switch to Manual Mode
        resp_manual = await client.post("/api/v1/orders/mode", json={"auto_mode": False})
        assert resp_manual.status_code == 200
        assert resp_manual.json()["auto_mode"] is False
        assert resp_manual.json()["mode"] == "MANUAL"

        # Switch back to Auto Mode
        resp_auto = await client.post("/api/v1/orders/mode", json={"auto_mode": True})
        assert resp_auto.status_code == 200
        assert resp_auto.json()["auto_mode"] is True
        assert resp_auto.json()["mode"] == "AUTO"


@pytest.mark.asyncio
async def test_manual_arbitrage_execution():
    from httpx import AsyncClient, ASGITransport
    from app.api.main import app
    from app.services.market_data_service import market_data_service
    import time

    now_ns = time.time_ns()
    market_data_service.orderbooks["okx"] = {
        "BTC/USDT": OrderBook("BTC/USDT", "okx", bids=[(67100.0, 5.0)], asks=[(67150.0, 5.0)], timestamp_ns=now_ns)
    }
    market_data_service.orderbooks["kraken"] = {
        "BTC/USDT": OrderBook("BTC/USDT", "kraken", bids=[(67350.0, 5.0)], asks=[(67400.0, 5.0)], timestamp_ns=now_ns)
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "symbol": "BTC/USDT",
            "buy_exchange": "okx",
            "sell_exchange": "kraken",
            "target_qty": 0.01,
            "price_buy": 67150.0,
            "price_sell": 67350.0
        }
        resp = await client.post("/api/v1/orders/execute-manual", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "SUCCESS"
        assert data["buy_exchange"] == "okx"
        assert data["sell_exchange"] == "kraken"
        assert data["outcome_tag"] == "MANUAL_ENTRY"
        assert data["net_pnl"] > 0


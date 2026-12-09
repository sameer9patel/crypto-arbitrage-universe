"""
Orders & PnL History Routes
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Dict, Any, Optional
from app.core.database import get_db
from app.core.models import OrderRecord, PnLRecord, RiskEventRecord
from app.services.execution_service import execution_service
from app.services.event_bus import event_bus

router = APIRouter(prefix="/orders", tags=["Orders & PnL"])

@router.get("/history")
async def get_order_history(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db)
):
    query = select(OrderRecord).order_by(desc(OrderRecord.created_at)).limit(limit)
    res = await db.execute(query)
    orders = res.scalars().all()
    return [
        {
            "id": o.id,
            "client_order_id": o.client_order_id,
            "exchange": o.exchange,
            "symbol": o.symbol,
            "side": o.side,
            "type": o.order_type,
            "price": o.price,
            "quantity": o.quantity,
            "filled_qty": o.filled_qty,
            "status": o.status,
            "leg": o.leg_number,
            "pair_order_id": o.pair_order_id,
            "fee": o.fee,
            "fee_currency": o.fee_currency,
            "latency_ms": o.latency_ms,
            "is_paper": o.is_paper,
            "created_at": o.created_at.isoformat() if o.created_at else None
        }
        for o in orders
    ]

@router.get("/pnl")
async def get_pnl_history(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db)
):
    query = select(PnLRecord).order_by(desc(PnLRecord.timestamp)).limit(limit)
    res = await db.execute(query)
    records = res.scalars().all()

    total_net_pnl = sum(r.net_pnl_usd for r in records)
    total_fees = sum(r.total_fees_usd for r in records)

    return {
        "total_net_pnl_usd": round(total_net_pnl, 2),
        "total_fees_usd": round(total_fees, 2),
        "total_trades_count": execution_service.total_trades_count,
        "successful_trades_count": execution_service.successful_trades_count,
        "orphaned_legs_count": execution_service.orphaned_legs_count,
        "recent_trades": [
            {
                "id": r.id,
                "pair_id": r.pair_id,
                "symbol": r.symbol,
                "buy_exchange": r.buy_exchange,
                "sell_exchange": r.sell_exchange,
                "qty": r.qty,
                "buy_price": r.buy_fill_price,
                "sell_price": r.sell_fill_price,
                "gross_pnl_usd": r.gross_pnl_usd,
                "fees_usd": r.total_fees_usd,
                "net_pnl_usd": r.net_pnl_usd,
                "net_pnl_pct": r.net_pnl_pct,
                "is_paper": r.is_paper,
                "latency_ms": r.execution_latency_ms,
                "timestamp": r.timestamp.isoformat() if r.timestamp else None
            }
            for r in records
        ]
    }

from pydantic import BaseModel
from app.services.market_data_service import market_data_service
from app.adapters.base import OrderBook
import time

class TestTradeRequest(BaseModel):
    symbol: str = "BTC/USDT"
    buy_exchange: str = "binance"
    sell_exchange: str = "bybit"
    target_qty: float = 0.01
    buy_price: float = 67000.0
    sell_price: float = 67250.0

@router.post("/execute-test-trade")
async def execute_test_trade(req: TestTradeRequest):
    """Executes a controlled test arbitrage trade to verify journal & ledger reconciliation"""
    # Seed books to ensure exact fill in paper trading
    now_ns = time.time_ns()
    if req.buy_exchange not in market_data_service.orderbooks:
        market_data_service.orderbooks[req.buy_exchange] = {}
    if req.sell_exchange not in market_data_service.orderbooks:
        market_data_service.orderbooks[req.sell_exchange] = {}

    market_data_service.orderbooks[req.buy_exchange][req.symbol] = OrderBook(
        symbol=req.symbol, exchange=req.buy_exchange,
        bids=[(req.buy_price - 10, 5.0)], asks=[(req.buy_price, 5.0)],
        timestamp_ns=now_ns
    )
    market_data_service.orderbooks[req.sell_exchange][req.symbol] = OrderBook(
        symbol=req.symbol, exchange=req.sell_exchange,
        bids=[(req.sell_price, 5.0)], asks=[(req.sell_price + 10, 5.0)],
        timestamp_ns=now_ns
    )

    opp = {
        "symbol": req.symbol,
        "buy_exchange": req.buy_exchange,
        "sell_exchange": req.sell_exchange,
        "target_qty": req.target_qty,
        "buy_vwap": req.buy_price,
        "sell_vwap": req.sell_price,
        "slippage_buy_pct": 0.0,
        "slippage_sell_pct": 0.0,
        "executable": True
    }
    result = await execution_service.execute_opportunity(opp)
    return result

@router.get("/orphans")
async def get_orphan_events(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    query = select(RiskEventRecord).filter(RiskEventRecord.event_type == "ORPHANED_LEG").order_by(desc(RiskEventRecord.timestamp)).limit(limit)
    res = await db.execute(query)
    events = res.scalars().all()
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "severity": e.severity,
            "symbol": e.symbol,
            "message": e.message,
            "timestamp": e.timestamp.isoformat() if e.timestamp else None
        }
        for e in events
    ]


# ================= MODE CONTROLLER (AUTO vs MANUAL) =================

class TradingModeRequest(BaseModel):
    auto_mode: bool

class ManualArbitrageRequest(BaseModel):
    symbol: str = "BTC/USDT"
    buy_exchange: str = "bybit"
    sell_exchange: str = "binance"
    target_qty: float = 0.01
    price_buy: Optional[float] = None
    price_sell: Optional[float] = None

@router.get("/mode")
async def get_trading_mode():
    """Returns current trading mode: AUTO or MANUAL"""
    return {
        "auto_mode": execution_service.auto_trading_enabled,
        "mode": "AUTO" if execution_service.auto_trading_enabled else "MANUAL",
        "description": "Auto Mode trades top opportunities with priority. Manual Mode enables user-driven order placement."
    }

@router.post("/mode")
async def set_trading_mode(req: TradingModeRequest):
    """Switches system between Auto Mode and Manual Mode"""
    execution_service.auto_trading_enabled = req.auto_mode
    mode_str = "AUTO" if req.auto_mode else "MANUAL"
    await event_bus.publish("execution.mode_change", {
        "auto_mode": req.auto_mode,
        "mode": mode_str,
        "timestamp": time.time()
    })

    immediate_trade = None
    if req.auto_mode:
        from app.services.balance_service import balance_service
        balance_service.auto_rebalance_inventory()
        immediate_trade = await execution_service.trigger_immediate_auto_trade()

    return {
        "success": True,
        "auto_mode": execution_service.auto_trading_enabled,
        "mode": mode_str,
        "message": f"Arbitrage execution switched to {mode_str} Mode.",
        "immediate_trade": immediate_trade
    }

@router.post("/execute-manual")
async def execute_manual_arbitrage(req: ManualArbitrageRequest):
    """
    Executes user-directed manual two-leg arbitrage trade across selected exchanges.
    Considers net spread, fees, slippage, latency, and logs directly to journal and PnL monitor.
    """
    if req.buy_exchange.lower() == req.sell_exchange.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Buy and Sell exchanges must be distinct for cross-exchange arbitrage."
        )

    # Resolve live prices if not provided
    buy_book = market_data_service.get_orderbook(req.buy_exchange.lower(), req.symbol)
    sell_book = market_data_service.get_orderbook(req.sell_exchange.lower(), req.symbol)

    if not buy_book or not sell_book:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Live orderbooks unavailable for {req.buy_exchange} or {req.sell_exchange} on {req.symbol}"
        )

    buy_vwap, _ = market_data_service.compute_vwap(buy_book.asks, req.target_qty) if buy_book.asks else (None, 0)
    sell_vwap, _ = market_data_service.compute_vwap(sell_book.bids, req.target_qty) if sell_book.bids else (None, 0)

    buy_price = req.price_buy or buy_vwap or (buy_book.best_ask[0] if buy_book.best_ask else 100.0)
    sell_price = req.price_sell or sell_vwap or (sell_book.best_bid[0] if sell_book.best_bid else 100.0)

    opp = {
        "symbol": req.symbol,
        "buy_exchange": req.buy_exchange.lower(),
        "sell_exchange": req.sell_exchange.lower(),
        "target_qty": req.target_qty,
        "buy_vwap": buy_price,
        "sell_vwap": sell_price,
        "slippage_buy_pct": 0.001,
        "slippage_sell_pct": 0.001,
        "executable": True
    }

    result = await execution_service.execute_opportunity(opp, is_manual=True)
    return result


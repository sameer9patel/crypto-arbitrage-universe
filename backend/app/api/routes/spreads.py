"""
Spreads & Orderbook Routes
"""

from fastapi import APIRouter, Query, HTTPException
from typing import List, Dict, Any, Optional
from app.services.spread_engine import spread_engine
from app.services.market_data_service import market_data_service

router = APIRouter(prefix="/spreads", tags=["Spreads & Market Data"])

@router.get("/active")
async def get_active_spreads():
    """Returns the latest evaluated cross-exchange spreads across all pairs"""
    opps = [opp.to_dict() for opp in spread_engine.latest_opportunities.values()]
    # Sort with executable first, then highest net spread
    opps.sort(key=lambda x: (x["executable"], x["net_spread_pct"]), reverse=True)
    return {
        "count": len(opps),
        "min_net_spread_threshold_pct": spread_engine.min_net_spread_pct,
        "opportunities": opps
    }

@router.get("/orderbook")
async def get_orderbook(
    exchange: str = Query(..., description="binance | bybit"),
    symbol: str = Query(..., description="e.g. BTC/USDT"),
    depth: int = Query(20, ge=5, le=100)
):
    """Returns L2 orderbook snapshot with top 20 levels and age in milliseconds"""
    book = market_data_service.get_orderbook(exchange.lower(), symbol)
    if not book:
        raise HTTPException(status_code=404, detail=f"No orderbook found for {symbol} on {exchange}")

    return {
        "exchange": exchange,
        "symbol": symbol,
        "age_ms": round(book.age_ms(), 1),
        "is_fresh": market_data_service.is_orderbook_fresh(book),
        "mid_price": book.mid_price,
        "best_bid": book.best_bid,
        "best_ask": book.best_ask,
        "bids": book.bids[:depth],
        "asks": book.asks[:depth],
        "server_offset_ms": round(book.server_time_offset_ms, 2)
    }

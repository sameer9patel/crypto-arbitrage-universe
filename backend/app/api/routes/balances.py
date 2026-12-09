"""
Multi-Exchange Balances & Inventory Skew Routes
"""

from fastapi import APIRouter
from app.services.balance_service import balance_service

router = APIRouter(prefix="/balances", tags=["Balances & Inventory"])

@router.get("")
@router.get("/")
async def get_balances():
    """Returns real-time free and total balances per exchange with buffer deductions"""
    data = {}
    for ex, assets in balance_service.live_balances.items():
        data[ex] = {}
        for asset, bal in assets.items():
            usable = balance_service.get_available_balance(ex, asset)
            data[ex][asset] = {
                "free": bal.free,
                "locked": bal.locked,
                "total": bal.total,
                "usable_after_10pct_buffer": round(usable, 4),
                "usd_value": bal.usd_value
            }
    return {
        "balances": data,
        "fee_buffer_reserved_pct": balance_service.min_buffer_pct
    }

@router.get("/skew")
async def get_inventory_skew():
    """Returns inventory skew distribution between Binance and Bybit"""
    assets = ["BTC", "ETH", "SOL", "USDT"]
    return {
        asset: balance_service.calculate_inventory_skew(asset)
        for asset in assets
    }

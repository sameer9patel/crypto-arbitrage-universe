"""
Risk Management Routes & Kill-Switch Controls
"""

from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.services.risk_service import risk_service
from app.core.config import settings

router = APIRouter(prefix="/risk", tags=["Risk Controls"])

class KillSwitchTriggerRequest(BaseModel):
    reason: str
    actor: Optional[str] = "admin"

class KillSwitchResetRequest(BaseModel):
    totp_code: str
    actor: Optional[str] = "admin"

class UpdateRiskLimitsRequest(BaseModel):
    totp_code: str
    min_net_spread_pct: Optional[float] = None
    max_position_pct: Optional[float] = None
    max_exposure_exchange_pct: Optional[float] = None
    max_daily_loss_pct: Optional[float] = None
    max_slippage_tolerance_pct: Optional[float] = None

@router.get("/status")
async def get_risk_status():
    """Returns current kill-switch state, circuit breakers, and limit metrics"""
    max_loss_usd = risk_service.total_equity_usd * (risk_service.max_daily_loss_pct / 100.0)
    loss_remaining_usd = max(0.0, max_loss_usd + risk_service.daily_pnl_usd)

    return {
        "kill_switch_active": risk_service.kill_switch_active,
        "kill_switch_reason": risk_service.kill_switch_reason,
        "kill_switch_triggered_at": risk_service.kill_switch_triggered_at,
        "circuit_breakers": {},
        "daily_pnl_usd": round(risk_service.daily_pnl_usd, 2),
        "max_daily_loss_limit_usd": round(max_loss_usd, 2),
        "daily_loss_cushion_remaining_usd": round(loss_remaining_usd, 2),
        "total_equity_usd": risk_service.total_equity_usd,
        "open_orders_count": risk_service.open_orders_count,
        "max_open_orders": risk_service.max_open_orders,
        "limits": {
            "min_net_spread_pct": settings.MIN_NET_SPREAD_PCT,
            "max_position_pct": risk_service.max_position_pct,
            "max_exposure_exchange_pct": risk_service.max_exposure_exchange_pct,
            "max_daily_loss_pct": risk_service.max_daily_loss_pct,
            "max_slippage_tolerance_pct": risk_service.max_slippage_tolerance_pct,
            "min_balance_buffer_pct": settings.MIN_BALANCE_BUFFER_PCT,
            "orderbook_staleness_max_ms": settings.ORDERBOOK_STALENESS_MAX_MS
        }
    }

@router.post("/kill-switch/trigger")
async def trigger_emergency_kill_switch(req: KillSwitchTriggerRequest):
    """Instantly trips the kill-switch and halts all trade execution"""
    risk_service.trigger_kill_switch(reason=req.reason, actor=req.actor or "admin")
    return {
        "success": True,
        "message": f"EMERGENCY KILL-SWITCH ACTIVATED: {req.reason}",
        "kill_switch_active": True
    }

@router.post("/kill-switch/reset")
async def reset_emergency_kill_switch(req: KillSwitchResetRequest):
    """Resets kill switch - STRICTLY requires valid 2FA TOTP token"""
    success, message = risk_service.reset_kill_switch(totp_code=req.totp_code, actor=req.actor or "admin")
    if not success:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=message)
    return {
        "success": True,
        "message": message,
        "kill_switch_active": False
    }

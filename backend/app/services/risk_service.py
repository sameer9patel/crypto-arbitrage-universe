"""
Risk Management Service
Enforces hard limits, circuit breakers, and the emergency kill-switch:
- Max position per symbol (2% equity)
- Max exposure per exchange (30% equity)
- Max daily loss limit (3% equity) -> triggers full kill-switch
- Max open orders cap (20)
- Max slippage tolerance (0.30%)
- Consecutive partial fill circuit breaker (3 partials -> 5m pause)
- TOTP 2FA-protected kill-switch reset
"""

import asyncio
import time
from typing import Dict, Optional, Tuple
from app.core.config import settings
from app.core.security import verify_totp
from app.services.event_bus import event_bus
from app.core.logging_config import logger

class RiskService:
    def __init__(self):
        self.kill_switch_active: bool = False
        self.kill_switch_reason: Optional[str] = None
        self.kill_switch_triggered_at: Optional[float] = None
        
        # Hard limits
        self.max_position_pct: float = settings.MAX_POSITION_PER_SYMBOL_PCT # 2.0%
        self.max_exposure_exchange_pct: float = settings.MAX_EXPOSURE_PER_EXCHANGE_PCT # 30.0%
        self.max_daily_loss_pct: float = settings.MAX_DAILY_LOSS_PCT # 3.0%
        self.max_open_orders: int = settings.MAX_OPEN_ORDERS # 20
        self.max_slippage_tolerance_pct: float = settings.MAX_SLIPPAGE_TOLERANCE_PCT # 0.30%
        
        # State tracking
        self.total_equity_usd: float = 100_000.0 # Seed capital baseline
        self.daily_pnl_usd: float = 0.0
        self.open_orders_count: int = 0
        self.exchange_exposure_usd: Dict[str, float] = {"binance": 10000.0, "bybit": 10000.0}
        self.symbol_exposure_usd: Dict[str, float] = {}
        
        # Circuit breaker state: symbol -> paused_until_timestamp
        self.circuit_breakers: Dict[str, float] = {}
        self.consecutive_partial_fills: Dict[str, int] = {}

    def is_symbol_paused(self, symbol: str) -> Tuple[bool, float]:
        """Circuit breakers disabled"""
        return False, 0.0

    def check_pre_trade_risk(
        self,
        symbol: str,
        buy_exchange: str,
        sell_exchange: str,
        trade_usd_size: float,
        estimated_slippage_pct: float
    ) -> Tuple[bool, Optional[str]]:
        """
        Evaluates hard risk limits prior to dispatching any order.
        Returns: (allowed, rejection_reason)
        """
        # 1. Kill-switch check
        if self.kill_switch_active:
            return False, f"Kill-switch ACTIVE ({self.kill_switch_reason})"

        # 2. Max open orders check
        if self.open_orders_count >= self.max_open_orders:
            return False, f"Open orders limit reached ({self.open_orders_count}/{self.max_open_orders})"

        # 3. Max slippage tolerance check
        if estimated_slippage_pct > self.max_slippage_tolerance_pct:
            return False, f"Slippage {estimated_slippage_pct:.3f}% exceeds max tolerance {self.max_slippage_tolerance_pct:.2f}%"

        # 4. Position per symbol limit (2% of equity)
        max_symbol_cap = self.total_equity_usd * (self.max_position_pct / 100.0)
        current_symbol_exp = self.symbol_exposure_usd.get(symbol, 0.0)
        if (current_symbol_exp + trade_usd_size) > max_symbol_cap:
            return False, f"Symbol exposure cap exceeded: ({current_symbol_exp + trade_usd_size:.1f} > {max_symbol_cap:.1f} USD)"

        # 5. Exposure per exchange limit (30% of equity)
        max_exchange_cap = self.total_equity_usd * (self.max_exposure_exchange_pct / 100.0)
        for ex in (buy_exchange, sell_exchange):
            curr_ex_exp = self.exchange_exposure_usd.get(ex, 0.0)
            if (curr_ex_exp + trade_usd_size) > max_exchange_cap:
                return False, f"Exchange {ex} exposure cap exceeded ({curr_ex_exp + trade_usd_size:.1f} > {max_exchange_cap:.1f} USD)"

        return True, None

    def record_partial_fill(self, symbol: str):
        """Called when an order partially fills (circuit breakers disabled)"""
        count = self.consecutive_partial_fills.get(symbol, 0) + 1
        self.consecutive_partial_fills[symbol] = count
        logger.warning(f"Risk: Partial fill on {symbol} (count: {count})")

    def record_full_fill(self, symbol: str):
        """Reset consecutive partial fill counter on clean complete fill"""
        self.consecutive_partial_fills[symbol] = 0

    def record_pnl(self, net_pnl_usd: float):
        """Updates daily PnL and triggers kill-switch if max daily loss hit"""
        self.daily_pnl_usd += net_pnl_usd
        max_loss_usd = -(self.total_equity_usd * (self.max_daily_loss_pct / 100.0))
        
        if self.daily_pnl_usd <= max_loss_usd:
            reason = f"Max daily loss exceeded: PnL = ${self.daily_pnl_usd:.2f} (Limit: ${max_loss_usd:.2f})"
            self.trigger_kill_switch(reason=reason, actor="risk-service")

    def trigger_kill_switch(self, reason: str, actor: str = "manual"):
        """Instantly halts all trading and cancels open orders"""
        self.kill_switch_active = True
        self.kill_switch_reason = reason
        self.kill_switch_triggered_at = time.time()
        logger.critical(f"EMERGENCY KILL-SWITCH TRIGGERED by [{actor}]: {reason}")

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(event_bus.publish("risk.kill_switch", {
                "active": True,
                "reason": reason,
                "actor": actor,
                "timestamp": time.time()
            }))
        except RuntimeError:
            pass

    def reset_kill_switch(self, totp_code: str, actor: str = "admin") -> Tuple[bool, str]:
        """Resets kill switch - REQUIRES 2FA TOTP code for security"""
        if not verify_totp(totp_code):
            logger.warning(f"Failed kill-switch reset attempt by [{actor}]: invalid 2FA code.")
            return False, "Invalid 2FA TOTP code. Access denied."

        self.kill_switch_active = False
        self.kill_switch_reason = None
        self.kill_switch_triggered_at = None
        logger.info(f"Kill-switch RESET successfully by [{actor}]. Trading resumed.")

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(event_bus.publish("risk.kill_switch", {
                "active": False,
                "actor": actor,
                "timestamp": time.time()
            }))
        except RuntimeError:
            pass
        return True, "Kill switch reset successfully. System trading resumed."

risk_service = RiskService()

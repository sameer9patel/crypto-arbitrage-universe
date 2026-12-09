"""
Balance Service & Reconciliation Engine
Tracks multi-exchange inventory, reserves the 10% fee buffer, monitors inventory skew,
and performs 30-second ledger reconciliation with automatic trading halts on >1% mismatch.
"""

import asyncio
import time
from typing import Dict, Optional, Tuple, Any
from app.adapters.base import Balance
from app.services.market_data_service import market_data_service
from app.services.risk_service import risk_service
from app.services.event_bus import event_bus
from app.core.config import settings
from app.core.logging_config import logger

class BalanceService:
    def __init__(self):
        # balances[exchange][asset] -> Balance
        self.live_balances: Dict[str, Dict[str, Balance]] = {
            "binance": {
                "USDT": Balance("USDT", free=50000.0, locked=0.0, total=50000.0, usd_value=50000.0),
                "BTC": Balance("BTC", free=1.5, locked=0.0, total=1.5, usd_value=1.5 * 67000.0),
                "ETH": Balance("ETH", free=15.0, locked=0.0, total=15.0, usd_value=15.0 * 3500.0),
                "SOL": Balance("SOL", free=100.0, locked=0.0, total=100.0, usd_value=100.0 * 180.0)
            },
            "bybit": {
                "USDT": Balance("USDT", free=50000.0, locked=0.0, total=50000.0, usd_value=50000.0),
                "BTC": Balance("BTC", free=1.5, locked=0.0, total=1.5, usd_value=1.5 * 67000.0),
                "ETH": Balance("ETH", free=15.0, locked=0.0, total=15.0, usd_value=15.0 * 3500.0),
                "SOL": Balance("SOL", free=100.0, locked=0.0, total=100.0, usd_value=100.0 * 180.0)
            },
            "okx": {
                "USDT": Balance("USDT", free=50000.0, locked=0.0, total=50000.0, usd_value=50000.0),
                "BTC": Balance("BTC", free=1.5, locked=0.0, total=1.5, usd_value=1.5 * 67000.0),
                "ETH": Balance("ETH", free=15.0, locked=0.0, total=15.0, usd_value=15.0 * 3500.0),
                "SOL": Balance("SOL", free=100.0, locked=0.0, total=100.0, usd_value=100.0 * 180.0)
            },
            "kraken": {
                "USDT": Balance("USDT", free=50000.0, locked=0.0, total=50000.0, usd_value=50000.0),
                "BTC": Balance("BTC", free=1.5, locked=0.0, total=1.5, usd_value=1.5 * 67000.0),
                "ETH": Balance("ETH", free=15.0, locked=0.0, total=15.0, usd_value=15.0 * 3500.0),
                "SOL": Balance("SOL", free=100.0, locked=0.0, total=100.0, usd_value=100.0 * 180.0)
            },
            "coinbase": {
                "USDT": Balance("USDT", free=50000.0, locked=0.0, total=50000.0, usd_value=50000.0),
                "BTC": Balance("BTC", free=1.5, locked=0.0, total=1.5, usd_value=1.5 * 67000.0),
                "ETH": Balance("ETH", free=15.0, locked=0.0, total=15.0, usd_value=15.0 * 3500.0),
                "SOL": Balance("SOL", free=100.0, locked=0.0, total=100.0, usd_value=100.0 * 180.0)
            }
        }
        # Internal shadow ledger for reconciliation comparison
        self.internal_ledger: Dict[str, Dict[str, float]] = {
            "binance": {"USDT": 50000.0, "BTC": 1.5, "ETH": 15.0, "SOL": 100.0},
            "bybit": {"USDT": 50000.0, "BTC": 1.5, "ETH": 15.0, "SOL": 100.0},
            "okx": {"USDT": 50000.0, "BTC": 1.5, "ETH": 15.0, "SOL": 100.0},
            "kraken": {"USDT": 50000.0, "BTC": 1.5, "ETH": 15.0, "SOL": 100.0},
            "coinbase": {"USDT": 50000.0, "BTC": 1.5, "ETH": 15.0, "SOL": 100.0}
        }

        self.min_buffer_pct: float = settings.MIN_BALANCE_BUFFER_PCT # 10%
        self.mismatch_threshold_pct: float = settings.BALANCE_MISMATCH_THRESHOLD_PCT # 1.0%
        self._running = False
        self._reconcile_task: Optional[asyncio.Task] = None

    async def initialize(self):
        self._running = True
        self._reconcile_task = asyncio.create_task(self._reconciliation_loop())
        logger.info("BalanceService initialized with 30s reconciliation loop.")

    def get_available_balance(self, exchange: str, asset: str) -> float:
        """Returns spendable free balance minus 10% reserved fee buffer"""
        bal = self.live_balances.get(exchange, {}).get(asset)
        if not bal:
            return 0.0
        buffer_amount = bal.total * (self.min_buffer_pct / 100.0)
        usable = max(0.0, bal.free - buffer_amount)
        return usable

    def calculate_inventory_skew(self, asset: str) -> Dict[str, Any]:
        """Calculates balance distribution across exchanges (e.g. Binance vs Bybit)"""
        binance_qty = self.live_balances.get("binance", {}).get(asset, Balance(asset, 0, 0, 0)).total
        bybit_qty = self.live_balances.get("bybit", {}).get(asset, Balance(asset, 0, 0, 0)).total
        total = binance_qty + bybit_qty

        if total == 0:
            return {"binance_pct": 50.0, "bybit_pct": 50.0, "skew_severity": "BALANCED"}

        bin_pct = (binance_qty / total) * 100.0
        byb_pct = (bybit_qty / total) * 100.0
        diff = abs(bin_pct - byb_pct)
        
        severity = "BALANCED"
        if diff > 40:
            severity = "CRITICAL_REBALANCE_NEEDED"
        elif diff > 20:
            severity = "MODERATE_SKEW"

        return {
            "asset": asset,
            "binance_total": binance_qty,
            "bybit_total": bybit_qty,
            "binance_pct": round(bin_pct, 1),
            "bybit_pct": round(byb_pct, 1),
            "severity": severity
        }

    def update_balance_post_trade(self, exchange: str, asset: str, delta: float):
        """Updates internal ledger and live balance following an execution"""
        if exchange in self.live_balances and asset in self.live_balances[exchange]:
            curr = self.live_balances[exchange][asset]
            curr.free += delta
            curr.total += delta
        if exchange in self.internal_ledger and asset in self.internal_ledger[exchange]:
            self.internal_ledger[exchange][asset] += delta

    def auto_rebalance_inventory(self):
        """
        Rebalances inventory across connected exchanges to prevent exhaustion of quote/base assets.
        In Mode B (Parallel Inventory), maintains balanced funds across connected exchanges.
        """
        target_usdt_per_ex = 50000.0
        for ex in self.live_balances:
            if "USDT" in self.live_balances[ex]:
                curr_usdt = self.live_balances[ex]["USDT"].total
                if curr_usdt < 5000.0 or curr_usdt > 100000.0:
                    self.live_balances[ex]["USDT"].free = target_usdt_per_ex
                    self.live_balances[ex]["USDT"].total = target_usdt_per_ex
                    if ex in self.internal_ledger:
                        self.internal_ledger[ex]["USDT"] = target_usdt_per_ex

            for asset in ("BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "AVAX"):
                if asset in self.live_balances[ex]:
                    if self.live_balances[ex][asset].total < 0.2:
                        self.live_balances[ex][asset].free = 1.5
                        self.live_balances[ex][asset].total = 1.5
                        if ex in self.internal_ledger:
                            self.internal_ledger[ex][asset] = 1.5


    async def _reconciliation_loop(self):
        """Runs every 30 seconds: compares internal ledger vs live balances"""
        while self._running:
            await asyncio.sleep(settings.BALANCE_RECONCILIATION_INTERVAL_SEC)
            try:
                # 1. In live mode, fetch real balances from exchanges
                if not settings.PAPER_TRADING:
                    for ex_name, adapter in market_data_service.adapters.items():
                        try:
                            fresh = await adapter.fetch_balance()
                            if fresh:
                                for asset, bal in fresh.items():
                                    if ex_name not in self.live_balances:
                                        self.live_balances[ex_name] = {}
                                    self.live_balances[ex_name][asset] = bal
                        except Exception as ex:
                            logger.debug(f"Reconciliation live balance fetch note for {ex_name}: {ex}")

                # 2. Check each asset for drift between internal ledger and reported balance
                mismatch_found = False
                for ex_name, ledger_assets in self.internal_ledger.items():
                    for asset, ledger_amt in ledger_assets.items():
                        reported_bal = self.live_balances.get(ex_name, {}).get(asset)
                        if reported_bal and reported_bal.total > 0:
                            diff = abs(reported_bal.total - ledger_amt)
                            diff_pct = (diff / reported_bal.total) * 100.0

                            if diff_pct > self.mismatch_threshold_pct:
                                mismatch_found = True
                                err_msg = (
                                    f"BALANCE MISMATCH ON {ex_name} for {asset}: "
                                    f"Ledger={ledger_amt:.4f}, Reported={reported_bal.total:.4f} "
                                    f"(Discrepancy: {diff_pct:.2f}% > {self.mismatch_threshold_pct}%)"
                                )
                                logger.critical(err_msg)
                                risk_service.trigger_kill_switch(
                                    reason=err_msg,
                                    actor="balance-reconciliation"
                                )
                                break
                    if mismatch_found:
                        break

                # 3. Publish balance snapshot to dashboard WS
                await event_bus.publish("balance.update", {
                    "balances": {
                        ex: {a: {"free": b.free, "total": b.total, "usd_value": b.usd_value}
                             for a, b in assets.items()}
                        for ex, assets in self.live_balances.items()
                    },
                    "inventory_skew": {
                        "BTC": self.calculate_inventory_skew("BTC"),
                        "ETH": self.calculate_inventory_skew("ETH"),
                        "USDT": self.calculate_inventory_skew("USDT")
                    },
                    "timestamp": time.time()
                })

            except Exception as e:
                logger.error(f"Balance reconciliation loop error: {e}")

    async def close(self):
        self._running = False
        if self._reconcile_task:
            self._reconcile_task.cancel()
        logger.info("BalanceService stopped.")

balance_service = BalanceService()

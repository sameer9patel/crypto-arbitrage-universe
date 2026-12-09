"""
Spread Engine - Cross-Exchange Net Spread Detection
Implements the exact quantitative arbitrage spread formula with:
- Top-of-book & VWAP book walking for target order size
- Realistic non-linear slippage estimation
- Fee modeling (taker fees, withdrawal, FX/stablecoin conversions)
- Depth adequacy check (3x size within 0.1% of mid)
- Staleness filter (<500ms)
- Adverse price move flip check (0.05%)
- Continuous opportunity emission
"""

import asyncio
import time
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple, Any
from app.adapters.base import OrderBook, FeeSchedule
from app.services.market_data_service import market_data_service
from app.services.event_bus import event_bus
from app.core.config import settings
from app.core.logging_config import logger

@dataclass
class SpreadOpportunity:
    id: str
    symbol: str
    buy_exchange: str
    sell_exchange: str
    target_qty: float
    buy_top_ask: float
    sell_top_bid: float
    buy_vwap: float
    sell_vwap: float
    gross_spread: float
    gross_spread_pct: float
    fee_buy_pct: float
    fee_sell_pct: float
    slippage_buy_pct: float
    slippage_sell_pct: float
    withdrawal_cost_pct: float
    fx_cost_pct: float
    net_spread: float
    net_spread_pct: float
    executable: bool
    rejection_reason: Optional[str] = None
    buy_book_age_ms: float = 0.0
    sell_book_age_ms: float = 0.0
    timestamp_ns: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SpreadEngine:
    def __init__(self):
        self.min_net_spread_pct: float = settings.MIN_NET_SPREAD_PCT
        self.orderbook_staleness_max_ms: int = settings.ORDERBOOK_STALENESS_MAX_MS
        self.adverse_move_flip_check_pct: float = settings.ADVERSE_MOVE_FLIP_CHECK_PCT
        self.depth_ratio_required: float = settings.DEPTH_RATIO_REQUIRED
        self.min_24h_volume_usd: float = settings.MIN_24H_VOLUME_USD
        
        self.latest_opportunities: Dict[str, SpreadOpportunity] = {}
        self._running = False
        self._scan_task: Optional[asyncio.Task] = None

    async def initialize(self):
        self._running = True
        self._scan_task = asyncio.create_task(self._continuous_scan_loop())
        logger.info(f"SpreadEngine initialized. Threshold: {self.min_net_spread_pct:.3f}% net spread.")

    def compute_spread(
        self,
        symbol: str,
        buy_exchange: str,
        sell_exchange: str,
        buy_book: OrderBook,
        sell_book: OrderBook,
        target_qty: float,
        fee_schedule_buy: Optional[FeeSchedule] = None,
        fee_schedule_sell: Optional[FeeSchedule] = None,
        is_mode_b_inventory: bool = True
    ) -> SpreadOpportunity:
        """
        Computes executable net spread for buying on buy_exchange and selling on sell_exchange.
        Walks orderbooks to calculate VWAP and slippage.
        """
        now_ns = time.time_ns()
        opp_id = f"opp_{symbol}_{buy_exchange}_{sell_exchange}_{int(time.time()*1000)}"

        # 1. Staleness check
        buy_age = buy_book.age_ms()
        sell_age = sell_book.age_ms()
        if buy_age > self.orderbook_staleness_max_ms or sell_age > self.orderbook_staleness_max_ms:
            return SpreadOpportunity(
                id=opp_id, symbol=symbol, buy_exchange=buy_exchange, sell_exchange=sell_exchange,
                target_qty=target_qty, buy_top_ask=buy_book.best_ask[0] if buy_book.best_ask else 0.0,
                sell_top_bid=sell_book.best_bid[0] if sell_book.best_bid else 0.0,
                buy_vwap=0.0, sell_vwap=0.0, gross_spread=0.0, gross_spread_pct=0.0,
                fee_buy_pct=0.0, fee_sell_pct=0.0, slippage_buy_pct=0.0, slippage_sell_pct=0.0,
                withdrawal_cost_pct=0.0, fx_cost_pct=0.0, net_spread=0.0, net_spread_pct=0.0,
                executable=False, rejection_reason=f"Stale orderbook: buy={buy_age:.1f}ms, sell={sell_age:.1f}ms (> {self.orderbook_staleness_max_ms}ms)",
                buy_book_age_ms=buy_age, sell_book_age_ms=sell_age, timestamp_ns=now_ns
            )

        # 2. Check top of book presence
        if not buy_book.best_ask or not sell_book.best_bid:
            return SpreadOpportunity(
                id=opp_id, symbol=symbol, buy_exchange=buy_exchange, sell_exchange=sell_exchange,
                target_qty=target_qty, buy_top_ask=0.0, sell_top_bid=0.0,
                buy_vwap=0.0, sell_vwap=0.0, gross_spread=0.0, gross_spread_pct=0.0,
                fee_buy_pct=0.0, fee_sell_pct=0.0, slippage_buy_pct=0.0, slippage_sell_pct=0.0,
                withdrawal_cost_pct=0.0, fx_cost_pct=0.0, net_spread=0.0, net_spread_pct=0.0,
                executable=False, rejection_reason="Empty bids or asks in orderbook",
                buy_book_age_ms=buy_age, sell_book_age_ms=sell_age, timestamp_ns=now_ns
            )

        buy_top_ask = buy_book.best_ask[0]
        sell_top_bid = sell_book.best_bid[0]

        # 3. Liquidity Depth Check (within 0.1% of mid price must be >= 3x target size)
        mid_buy = buy_book.mid_price or buy_top_ask
        mid_sell = sell_book.mid_price or sell_top_bid
        depth_buy = market_data_service.compute_depth_near_mid(buy_book.asks, mid_buy, pct_threshold=0.001)
        depth_sell = market_data_service.compute_depth_near_mid(sell_book.bids, mid_sell, pct_threshold=0.001)
        
        required_depth = target_qty * self.depth_ratio_required
        if depth_buy < required_depth or depth_sell < required_depth:
            return SpreadOpportunity(
                id=opp_id, symbol=symbol, buy_exchange=buy_exchange, sell_exchange=sell_exchange,
                target_qty=target_qty, buy_top_ask=buy_top_ask, sell_top_bid=sell_top_bid,
                buy_vwap=buy_top_ask, sell_vwap=sell_top_bid,
                gross_spread=(sell_top_bid - buy_top_ask) / buy_top_ask,
                gross_spread_pct=((sell_top_bid - buy_top_ask) / buy_top_ask) * 100.0,
                fee_buy_pct=0.1, fee_sell_pct=0.1, slippage_buy_pct=0.0, slippage_sell_pct=0.0,
                withdrawal_cost_pct=0.0, fx_cost_pct=0.0, net_spread=0.0, net_spread_pct=0.0,
                executable=False, rejection_reason=f"Insufficient depth within 0.1%: need {required_depth:.4f}, have buy={depth_buy:.4f}, sell={depth_sell:.4f}",
                buy_book_age_ms=buy_age, sell_book_age_ms=sell_age, timestamp_ns=now_ns
            )

        # 4. VWAP Book Walking for target_qty
        buy_vwap, filled_buy = market_data_service.compute_vwap(buy_book.asks, target_qty)
        sell_vwap, filled_sell = market_data_service.compute_vwap(sell_book.bids, target_qty)

        if not buy_vwap or not sell_vwap or filled_buy < target_qty or filled_sell < target_qty:
            return SpreadOpportunity(
                id=opp_id, symbol=symbol, buy_exchange=buy_exchange, sell_exchange=sell_exchange,
                target_qty=target_qty, buy_top_ask=buy_top_ask, sell_top_bid=sell_top_bid,
                buy_vwap=buy_vwap or 0.0, sell_vwap=sell_vwap or 0.0,
                gross_spread=0.0, gross_spread_pct=0.0,
                fee_buy_pct=0.0, fee_sell_pct=0.0, slippage_buy_pct=0.0, slippage_sell_pct=0.0,
                withdrawal_cost_pct=0.0, fx_cost_pct=0.0, net_spread=0.0, net_spread_pct=0.0,
                executable=False, rejection_reason="Orderbook depth insufficient to fill full order size",
                buy_book_age_ms=buy_age, sell_book_age_ms=sell_age, timestamp_ns=now_ns
            )

        # 5. Gross Spread (using top-of-book for reference, but VWAP for execution)
        gross_spread = (sell_top_bid - buy_top_ask) / buy_top_ask
        gross_spread_pct = gross_spread * 100.0

        # 6. Slippage computation
        # When buying: you pay VWAP which is >= best_ask
        slip_buy = (buy_vwap - buy_top_ask) / buy_top_ask
        # When selling: you receive VWAP which is <= best_bid
        slip_sell = (sell_top_bid - sell_vwap) / sell_top_bid

        # 7. Fee schedules (Taker fees on both sides)
        taker_fee_buy = fee_schedule_buy.taker_fee_rate if fee_schedule_buy else 0.0010 # 0.10%
        taker_fee_sell = fee_schedule_sell.taker_fee_rate if fee_schedule_sell else 0.0010 # 0.10%

        # 8. Transfer & FX costs
        if is_mode_b_inventory:
            # In MODE B (Parallel Inventory): no on-chain withdrawal needed per trade
            withdrawal_cost_pct = 0.0
        else:
            # Mode A: transfer arbitrage
            fixed_fee = fee_schedule_buy.withdrawal_fee if fee_schedule_buy else 0.0005
            withdrawal_cost_pct = fixed_fee / target_qty

        # FX / Stablecoin conversion cost (0.0 if same quote USDT-USDT)
        fx_cost_pct = 0.0

        # 9. Exact Net Spread Formula
        # net_spread = gross_spread - fees - slippages - withdrawal - fx
        net_spread = (
            gross_spread
            - taker_fee_buy
            - taker_fee_sell
            - slip_buy
            - slip_sell
            - withdrawal_cost_pct
            - fx_cost_pct
        )
        net_spread_pct = net_spread * 100.0

        # 10. Adverse Price Move Check
        # Reject if either leg's spread would flip negative on a 0.05% adverse move
        adverse_spread = (
            (sell_top_bid * (1.0 - (self.adverse_move_flip_check_pct / 100.0)) -
             buy_top_ask * (1.0 + (self.adverse_move_flip_check_pct / 100.0))) / buy_top_ask
            - taker_fee_buy - taker_fee_sell - slip_buy - slip_sell
        )
        if adverse_spread < 0:
            return SpreadOpportunity(
                id=opp_id, symbol=symbol, buy_exchange=buy_exchange, sell_exchange=sell_exchange,
                target_qty=target_qty, buy_top_ask=buy_top_ask, sell_top_bid=sell_top_bid,
                buy_vwap=buy_vwap, sell_vwap=sell_vwap, gross_spread=gross_spread,
                gross_spread_pct=gross_spread_pct, fee_buy_pct=taker_fee_buy * 100.0,
                fee_sell_pct=taker_fee_sell * 100.0, slippage_buy_pct=slip_buy * 100.0,
                slippage_sell_pct=slip_sell * 100.0, withdrawal_cost_pct=withdrawal_cost_pct * 100.0,
                fx_cost_pct=fx_cost_pct * 100.0, net_spread=net_spread, net_spread_pct=net_spread_pct,
                executable=False, rejection_reason=f"Fails 0.05% adverse move check (cushion would flip negative: {adverse_spread*100.0:.4f}%)",
                buy_book_age_ms=buy_age, sell_book_age_ms=sell_age, timestamp_ns=now_ns
            )

        # 11. Minimum Net Spread Threshold
        min_threshold_decimal = self.min_net_spread_pct / 100.0
        executable = net_spread >= min_threshold_decimal
        rejection_reason = None if executable else f"Net spread {net_spread_pct:.4f}% below minimum threshold {self.min_net_spread_pct:.3f}%"

        return SpreadOpportunity(
            id=opp_id,
            symbol=symbol,
            buy_exchange=buy_exchange,
            sell_exchange=sell_exchange,
            target_qty=target_qty,
            buy_top_ask=buy_top_ask,
            sell_top_bid=sell_top_bid,
            buy_vwap=buy_vwap,
            sell_vwap=sell_vwap,
            gross_spread=gross_spread,
            gross_spread_pct=gross_spread_pct,
            fee_buy_pct=taker_fee_buy * 100.0,
            fee_sell_pct=taker_fee_sell * 100.0,
            slippage_buy_pct=slip_buy * 100.0,
            slippage_sell_pct=slip_sell * 100.0,
            withdrawal_cost_pct=withdrawal_cost_pct * 100.0,
            fx_cost_pct=fx_cost_pct * 100.0,
            net_spread=net_spread,
            net_spread_pct=net_spread_pct,
            executable=executable,
            rejection_reason=rejection_reason,
            buy_book_age_ms=buy_age,
            sell_book_age_ms=sell_age,
            timestamp_ns=now_ns
        )

    async def _continuous_scan_loop(self):
        """Continuously scans orderbooks across all configured pairs and exchanges"""
        while self._running:
            try:
                exchanges = list(market_data_service.adapters.keys()) if market_data_service.adapters else ["binance", "bybit", "okx", "kraken", "coinbase"]
                for symbol in settings.DEFAULT_SYMBOLS:
                    # Estimate reasonable trade quantity based on reference mid price
                    # e.g. $500 trade size
                    ref_book = market_data_service.get_orderbook("binance", symbol) or market_data_service.get_orderbook("bybit", symbol)
                    mid = ref_book.mid_price if ref_book and ref_book.mid_price else 100.0
                    target_qty = settings.DEFAULT_TRADE_QTY_USD / mid

                    for buy_ex in exchanges:
                        for sell_ex in exchanges:
                            if buy_ex == sell_ex:
                                continue

                            buy_book = market_data_service.get_orderbook(buy_ex, symbol)
                            sell_book = market_data_service.get_orderbook(sell_ex, symbol)

                            if buy_book and sell_book:
                                opp = self.compute_spread(
                                    symbol=symbol,
                                    buy_exchange=buy_ex,
                                    sell_exchange=sell_ex,
                                    buy_book=buy_book,
                                    sell_book=sell_book,
                                    target_qty=target_qty,
                                    is_mode_b_inventory=True
                                )
                                key = f"{symbol}_{buy_ex}_{sell_ex}"
                                self.latest_opportunities[key] = opp

                                # Emit to EventBus for execution engine and websocket dashboard
                                await event_bus.publish("spread_engine.opportunity", opp.to_dict())

            except Exception as e:
                logger.error(f"SpreadEngine loop error: {e}")

            await asyncio.sleep(0.1) # 100ms scan cycle

    async def close(self):
        self._running = False
        if self._scan_task:
            self._scan_task.cancel()
        logger.info("SpreadEngine stopped.")

spread_engine = SpreadEngine()

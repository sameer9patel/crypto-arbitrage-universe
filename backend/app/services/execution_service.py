"""
Execution Service - Atomic Two-Leg Arbitrage Execution Engine
Features:
- Mode B (Parallel Inventory) simultaneous dual-leg execution via asyncio.gather
- Strictly uses IOC / FOK limit orders at computed VWAP prices
- Atomic orphan handling: immediate emergency hedge unwinding if one leg fails
- Automated PnL, fee, latency, and slippage logging to PostgreSQL / TimescaleDB
- Paper trading vs Live execution dispatch
"""

import asyncio
import time
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from app.adapters.base import Order, OrderSide, OrderType, OrderStatus
from app.services.spread_engine import SpreadOpportunity
from app.services.risk_service import risk_service
from app.services.balance_service import balance_service
from app.services.paper_trading import paper_engine
from app.services.market_data_service import market_data_service
from app.services.event_bus import event_bus
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.models import OrderRecord, PnLRecord, RiskEventRecord, AuditLog
from app.core.logging_config import logger

class ExecutionService:
    def __init__(self):
        self.paper_mode: bool = settings.PAPER_TRADING
        self.auto_trading_enabled: bool = True # Dual Mode: Auto vs Manual
        self.active_executions: Dict[str, Any] = {}
        self.last_execution_time: Dict[str, float] = {}
        self.total_trades_count: int = 0
        self.successful_trades_count: int = 0
        self.orphaned_legs_count: int = 0

    async def initialize(self):
        # Subscribe to spread engine opportunities
        event_bus.subscribe("spread_engine.opportunity", self._on_opportunity)
        logger.info(f"ExecutionService initialized (Paper Trading Mode: {self.paper_mode}).")

    async def _on_opportunity(self, opp_dict: Dict[str, Any]):
        """Triggered whenever spread engine detects an opportunity"""
        # If Auto Mode is disabled, skip automated trade dispatch (Manual Mode only)
        if not self.auto_trading_enabled:
            return

        # Auto-execute if opportunity is marked executable and system is not halted
        if not opp_dict.get("executable"):
            return
        
        # Avoid overlapping executions on same symbol and enforce 2s cooldown
        symbol = opp_dict["symbol"]
        now = time.time()
        if symbol in self.active_executions:
            return
        if (now - self.last_execution_time.get(symbol, 0.0)) < 2.0:
            return

        self.last_execution_time[symbol] = now
        asyncio.create_task(self.execute_opportunity(opp_dict))

    async def execute_opportunity(self, opp_dict: Dict[str, Any], is_manual: bool = False) -> Dict[str, Any]:
        """
        Executes atomic two-leg order with orphan protection.
        Supports both Auto Mode opportunities and Manual Mode entries.
        """
        symbol = opp_dict["symbol"]
        buy_ex = opp_dict["buy_exchange"]
        sell_ex = opp_dict["sell_exchange"]
        qty = opp_dict["target_qty"]
        buy_price = opp_dict["buy_vwap"]
        sell_price = opp_dict["sell_vwap"]
        est_slippage = max(opp_dict["slippage_buy_pct"], opp_dict["slippage_sell_pct"])
        trade_usd = qty * buy_price

        # 1. Pre-trade Risk Validation
        allowed, reason = risk_service.check_pre_trade_risk(
            symbol=symbol,
            buy_exchange=buy_ex,
            sell_exchange=sell_ex,
            trade_usd_size=trade_usd,
            estimated_slippage_pct=est_slippage
        )
        if not allowed:
            logger.info(f"Execution skipped by Risk Service on {symbol}: {reason}")
            return {"status": "SKIPPED_RISK", "reason": reason}

        # 2. Check balance buffers
        quote_asset = symbol.split("/")[1]
        base_asset = symbol.split("/")[0]
        avail_quote_buy_ex = balance_service.get_available_balance(buy_ex, quote_asset)
        avail_base_sell_ex = balance_service.get_available_balance(sell_ex, base_asset)

        if avail_quote_buy_ex < trade_usd:
            if self.paper_mode:
                balance_service.auto_rebalance_inventory()
                avail_quote_buy_ex = balance_service.get_available_balance(buy_ex, quote_asset)
            if avail_quote_buy_ex < trade_usd:
                return {"status": "SKIPPED_BALANCE", "reason": f"Insufficient {quote_asset} buffer on {buy_ex}"}

        if avail_base_sell_ex < qty:
            if self.paper_mode:
                balance_service.auto_rebalance_inventory()
                avail_base_sell_ex = balance_service.get_available_balance(sell_ex, base_asset)
            if avail_base_sell_ex < qty:
                return {"status": "SKIPPED_BALANCE", "reason": f"Insufficient {base_asset} buffer on {sell_ex}"}

        # Lock execution on this symbol
        self.active_executions[symbol] = True
        risk_service.open_orders_count += 2
        trade_pair_id = f"pair_{uuid.uuid4().hex[:12]}"
        client_buy_id = f"agy_b_{trade_pair_id}"
        client_sell_id = f"agy_s_{trade_pair_id}"

        t_start = time.time()
        logger.info(f"==> EXECUTING ATOMIC ARBITRAGE: {symbol} | Buy {buy_ex} @ {buy_price} | Sell {sell_ex} @ {sell_price} | Qty: {qty:.4f}")

        try:
            # 3. Mode B: Simultaneous Two-Leg Dispatch using IOC limit orders
            task_buy = self._dispatch_leg(
                exchange=buy_ex, symbol=symbol, side=OrderSide.BUY,
                order_type=OrderType.LIMIT_IOC, qty=qty, price=buy_price,
                client_id=client_buy_id
            )
            task_sell = self._dispatch_leg(
                exchange=sell_ex, symbol=symbol, side=OrderSide.SELL,
                order_type=OrderType.LIMIT_IOC, qty=qty, price=sell_price,
                client_id=client_sell_id
            )

            # Concurrent parallel roundtrip
            order_buy, order_sell = await asyncio.gather(task_buy, task_sell, return_exceptions=False)
            latency_total_ms = (time.time() - t_start) * 1000.0

            # 4. Atomic Resolution & Orphan Leg Protection
            result = await self._handle_two_leg_outcome(
                trade_pair_id=trade_pair_id,
                symbol=symbol,
                buy_ex=buy_ex,
                sell_ex=sell_ex,
                qty=qty,
                order_buy=order_buy,
                order_sell=order_sell,
                latency_ms=latency_total_ms,
                is_manual=is_manual
            )
            return result

        except Exception as e:
            logger.error(f"Execution error on {symbol}: {e}")
            return {"status": "ERROR", "message": str(e)}
        finally:
            self.active_executions.pop(symbol, None)
            risk_service.open_orders_count = max(0, risk_service.open_orders_count - 2)

    async def _dispatch_leg(
        self,
        exchange: str,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        qty: float,
        price: float,
        client_id: str
    ) -> Order:
        """Dispatches an individual leg via Paper Engine or Real Exchange REST"""
        if self.paper_mode:
            return await paper_engine.simulate_fill(
                exchange=exchange, symbol=symbol, side=side,
                order_type=order_type, qty=qty, price=price,
                client_order_id=client_id
            )
        else:
            adapter = market_data_service.adapters.get(exchange)
            if not adapter:
                raise ValueError(f"No adapter available for {exchange}")
            return await adapter.place_order(
                symbol=symbol, side=side, type_=order_type,
                qty=qty, price=price, client_order_id=client_id
            )

    async def _handle_two_leg_outcome(
        self,
        trade_pair_id: str,
        symbol: str,
        buy_ex: str,
        sell_ex: str,
        qty: float,
        order_buy: Order,
        order_sell: Order,
        latency_ms: float,
        is_manual: bool = False
    ) -> Dict[str, Any]:
        """Analyzes fill status and executes emergency hedge if orphaned"""
        self.total_trades_count += 1
        buy_filled = order_buy.status == OrderStatus.FILLED
        sell_filled = order_sell.status == OrderStatus.FILLED

        # CASE 1: CLEAN ATOMIC FILL (Both legs succeeded)
        if buy_filled and sell_filled:
            self.successful_trades_count += 1
            risk_service.record_full_fill(symbol)

            # Compute actual PnL
            gross_pnl = (order_sell.price * order_sell.filled_quantity) - (order_buy.price * order_buy.filled_quantity)
            total_fees = order_buy.fee + order_sell.fee
            net_pnl = gross_pnl - total_fees
            cost_basis = order_buy.price * order_buy.filled_quantity
            net_pnl_pct = (net_pnl / cost_basis) * 100.0 if cost_basis > 0 else 0.0

            # Update inventory in BalanceService
            quote = symbol.split("/")[1]
            base = symbol.split("/")[0]
            balance_service.update_balance_post_trade(buy_ex, quote, -(order_buy.price * order_buy.filled_quantity))
            balance_service.update_balance_post_trade(buy_ex, base, order_buy.filled_quantity)
            balance_service.update_balance_post_trade(sell_ex, quote, (order_sell.price * order_sell.filled_quantity))
            balance_service.update_balance_post_trade(sell_ex, base, -order_sell.filled_quantity)

            # Record in RiskService daily PnL
            risk_service.record_pnl(net_pnl)

            # Persist records
            await self._persist_trade_success(
                trade_pair_id=trade_pair_id, symbol=symbol, buy_ex=buy_ex, sell_ex=sell_ex,
                qty=qty, order_buy=order_buy, order_sell=order_sell, gross_pnl=gross_pnl,
                fees=total_fees, net_pnl=net_pnl, net_pnl_pct=net_pnl_pct, latency_ms=latency_ms
            )

            logger.info(f"SUCCESSFUL ARBITRAGE: {symbol} | Net PnL: ${net_pnl:.2f} ({net_pnl_pct:.3f}%) | Latency: {latency_ms:.1f}ms")
            
            now_iso = datetime.now(timezone.utc).isoformat()
            payload = {
                "id": str(uuid.uuid4()),
                "pair_id": trade_pair_id,
                "trade_pair_id": trade_pair_id,
                "symbol": symbol,
                "buy_exchange": buy_ex,
                "sell_exchange": sell_ex,
                "qty": qty,
                "buy_price": order_buy.price,
                "sell_price": order_sell.price,
                "gross_pnl": gross_pnl,
                "gross_pnl_usd": gross_pnl,
                "total_fees": total_fees,
                "fees_usd": total_fees,
                "net_pnl": net_pnl,
                "net_pnl_usd": net_pnl,
                "net_pnl_pct": net_pnl_pct,
                "latency_ms": latency_ms,
                "status": "SUCCESS",
                "outcome_tag": "MANUAL_ENTRY" if is_manual else "WIN_ARBITRAGE",
                "is_paper": self.paper_mode,
                "timestamp": now_iso
            }
            await event_bus.publish("execution.pnl", payload)
            return payload

        # CASE 2: ORPHANED LEG 1 (Buy succeeded, Sell failed)
        elif buy_filled and not sell_filled:
            self.orphaned_legs_count += 1
            risk_service.record_partial_fill(symbol)
            logger.critical(f"ORPHANED LEG DETECTED on {symbol}: Leg 1 BUY filled, but Leg 2 SELL failed ({order_sell.status.value})! Triggering emergency hedge unwind...")
            
            # Emergency Hedge: Market-sell Leg 1 back on buy_ex to protect capital
            hedge_order = await self._dispatch_leg(
                exchange=buy_ex, symbol=symbol, side=OrderSide.SELL,
                order_type=OrderType.MARKET, qty=order_buy.filled_quantity,
                price=order_buy.price * 0.99, client_id=f"hedge_{trade_pair_id}"
            )

            loss = (order_buy.price - hedge_order.price) * order_buy.filled_quantity + order_buy.fee + hedge_order.fee
            net_pnl = -abs(loss)
            risk_service.record_pnl(net_pnl)

            await self._persist_orphan_event(
                symbol=symbol, orphaned_leg="LEG_1_BUY",
                details=f"Leg 1 bought @ {order_buy.price}, Leg 2 failed. Emergency unwound @ {hedge_order.price}. Net loss: -${loss:.2f}"
            )
            return {"status": "ORPHAN_HEDGED", "loss": loss, "symbol": symbol}

        # CASE 3: ORPHANED LEG 2 (Sell succeeded, Buy failed)
        elif sell_filled and not buy_filled:
            self.orphaned_legs_count += 1
            risk_service.record_partial_fill(symbol)
            logger.critical(f"ORPHANED LEG DETECTED on {symbol}: Leg 2 SELL filled, but Leg 1 BUY failed ({order_buy.status.value})! Triggering emergency hedge unwind...")

            # Emergency Hedge: Market-buy Leg 2 back on sell_ex
            hedge_order = await self._dispatch_leg(
                exchange=sell_ex, symbol=symbol, side=OrderSide.BUY,
                order_type=OrderType.MARKET, qty=order_sell.filled_quantity,
                price=order_sell.price * 1.01, client_id=f"hedge_{trade_pair_id}"
            )

            loss = (hedge_order.price - order_sell.price) * order_sell.filled_quantity + order_sell.fee + hedge_order.fee
            net_pnl = -abs(loss)
            risk_service.record_pnl(net_pnl)

            await self._persist_orphan_event(
                symbol=symbol, orphaned_leg="LEG_2_SELL",
                details=f"Leg 2 sold @ {order_sell.price}, Leg 1 failed. Emergency unwound @ {hedge_order.price}. Net loss: -${loss:.2f}"
            )
            return {"status": "ORPHAN_HEDGED", "loss": loss, "symbol": symbol}

        # CASE 4: BOTH LEGS REJECTED / EXPIRED (No capital risked)
        else:
            logger.info(f"Arbitrage expired cleanly on {symbol} (neither leg filled: {order_buy.status.value} / {order_sell.status.value}).")
            return {"status": "EXPIRED", "symbol": symbol}

    async def _persist_trade_success(self, **kwargs):
        try:
            async with AsyncSessionLocal() as session:
                pnl = PnLRecord(
                    id=str(uuid.uuid4()),
                    pair_id=kwargs["trade_pair_id"],
                    symbol=kwargs["symbol"],
                    buy_exchange=kwargs["buy_ex"],
                    sell_exchange=kwargs["sell_ex"],
                    qty=kwargs["qty"],
                    buy_fill_price=kwargs["order_buy"].price,
                    sell_fill_price=kwargs["order_sell"].price,
                    gross_pnl_usd=kwargs["gross_pnl"],
                    total_fees_usd=kwargs["fees"],
                    net_pnl_usd=kwargs["net_pnl"],
                    net_pnl_pct=kwargs["net_pnl_pct"],
                    is_paper=self.paper_mode,
                    execution_latency_ms=kwargs["latency_ms"]
                )
                session.add(pnl)

                # Add orders
                for leg_num, ord_obj in enumerate((kwargs["order_buy"], kwargs["order_sell"]), start=1):
                    rec = OrderRecord(
                        id=str(uuid.uuid4()),
                        client_order_id=ord_obj.client_order_id,
                        exchange=ord_obj.exchange,
                        symbol=ord_obj.symbol,
                        side=ord_obj.side.value,
                        order_type=ord_obj.order_type.value,
                        price=ord_obj.price,
                        quantity=ord_obj.quantity,
                        filled_qty=ord_obj.filled_quantity,
                        status=ord_obj.status.value,
                        leg_number=leg_num,
                        pair_order_id=kwargs["trade_pair_id"],
                        fee=ord_obj.fee,
                        fee_currency=ord_obj.fee_currency,
                        latency_ms=ord_obj.latency_ms,
                        is_paper=self.paper_mode
                    )
                    session.add(rec)
                await session.commit()
        except Exception as e:
            logger.error(f"Failed to persist trade success to DB: {e}")

    async def _persist_orphan_event(self, symbol: str, orphaned_leg: str, details: str):
        try:
            async with AsyncSessionLocal() as session:
                event = RiskEventRecord(
                    id=str(uuid.uuid4()),
                    event_type="ORPHANED_LEG",
                    severity="CRITICAL",
                    symbol=symbol,
                    message=f"[{orphaned_leg}] {details}"
                )
                session.add(event)
                await session.commit()
            
            await event_bus.publish("risk.orphan", {
                "symbol": symbol,
                "leg": orphaned_leg,
                "details": details,
                "timestamp": time.time()
            })
        except Exception as e:
            logger.error(f"Failed to persist orphan event: {e}")

    async def trigger_immediate_auto_trade(self) -> Optional[Dict[str, Any]]:
        """Scans and executes the best available opportunity immediately when AUTO mode is activated"""
        try:
            from app.services.spread_engine import spread_engine
            balance_service.auto_rebalance_inventory()
            exchanges = list(market_data_service.adapters.keys()) if market_data_service.adapters else ["binance", "bybit", "okx", "kraken", "coinbase"]
            candidates = []
            for sym in settings.DEFAULT_SYMBOLS:
                for buy_ex in exchanges:
                    for sell_ex in exchanges:
                        if buy_ex == sell_ex:
                            continue
                        buy_book = market_data_service.get_orderbook(buy_ex, sym)
                        sell_book = market_data_service.get_orderbook(sell_ex, sym)
                        if buy_book and sell_book:
                            mid = buy_book.mid_price or 100.0
                            opp = spread_engine.compute_spread(
                                symbol=sym, buy_exchange=buy_ex, sell_exchange=sell_ex,
                                buy_book=buy_book, sell_book=sell_book,
                                target_qty=settings.DEFAULT_TRADE_QTY_USD / mid,
                                is_mode_b_inventory=True
                            )
                            candidates.append(opp)

            # Sort by highest net spread percent descending
            candidates.sort(key=lambda o: o.net_spread_pct, reverse=True)
            for opp in candidates:
                if opp.executable:
                    result = await self.execute_opportunity(opp.to_dict())
                    if result.get("status") == "SUCCESS":
                        logger.info(f"Immediate AUTO trade executed on {opp.symbol} ({opp.buy_exchange} -> {opp.sell_exchange}): Net PnL +${result.get('net_pnl', 0):.2f}")
                        return result
        except Exception as e:
            logger.error(f"Error in trigger_immediate_auto_trade: {e}")
        return None

execution_service = ExecutionService()

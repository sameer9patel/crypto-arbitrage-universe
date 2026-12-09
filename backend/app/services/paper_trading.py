"""
Paper Trading Simulation Engine
Simulates realistic order execution against live L2 orderbook depth without risking capital:
- Matches limit prices against current bids/asks
- Computes realistic slippage and volume constraints
- Injects realistic network roundtrip latency (20-50ms)
- Applies taker fee schedule
"""

import asyncio
import random
import time
from typing import Optional
from app.adapters.base import Order, OrderBook, OrderSide, OrderType, OrderStatus
from app.services.market_data_service import market_data_service

class PaperTradingEngine:
    @staticmethod
    async def simulate_fill(
        exchange: str,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        qty: float,
        price: float,
        client_order_id: str
    ) -> Order:
        """
        Simulates order against current real orderbook.
        """
        # Inject realistic network roundtrip latency
        simulated_latency_ms = random.uniform(22.0, 48.0)
        await asyncio.sleep(simulated_latency_ms / 1000.0)

        book: Optional[OrderBook] = market_data_service.get_orderbook(exchange, symbol)
        
        # If no orderbook available, reject
        if not book:
            return Order(
                order_id=f"paper_{int(time.time()*1000)}",
                client_order_id=client_order_id,
                exchange=exchange,
                symbol=symbol,
                side=side,
                order_type=order_type,
                price=price,
                quantity=qty,
                filled_quantity=0.0,
                status=OrderStatus.REJECTED,
                latency_ms=simulated_latency_ms
            )

        # Check match against book
        levels = book.asks if side == OrderSide.BUY else book.bids
        vwap, filled = market_data_service.compute_vwap(levels, qty)

        # In IOC/FOK: if price is worse than limit price, order expires or rejects
        if side == OrderSide.BUY:
            # We are buying: limit price must be >= vwap
            if vwap is not None and vwap <= (price * 1.0002): # allow tiny margin
                status = OrderStatus.FILLED
                fill_price = vwap
                filled_qty = qty
            else:
                status = OrderStatus.EXPIRED if order_type == OrderType.LIMIT_IOC else OrderStatus.REJECTED
                fill_price = price
                filled_qty = 0.0
        else:
            # We are selling: limit price must be <= vwap
            if vwap is not None and vwap >= (price * 0.9998):
                status = OrderStatus.FILLED
                fill_price = vwap
                filled_qty = qty
            else:
                status = OrderStatus.EXPIRED if order_type == OrderType.LIMIT_IOC else OrderStatus.REJECTED
                fill_price = price
                filled_qty = 0.0

        # Calculate standard 0.10% taker fee
        fee_rate = 0.0010
        fee = (filled_qty * fill_price) * fee_rate if filled_qty > 0 else 0.0

        return Order(
            order_id=f"paper_{exchange[:3]}_{int(time.time()*1000)}_{random.randint(10,99)}",
            client_order_id=client_order_id,
            exchange=exchange,
            symbol=symbol,
            side=side,
            order_type=order_type,
            price=fill_price,
            quantity=qty,
            filled_quantity=filled_qty,
            status=status,
            fee=fee,
            fee_currency="USDT",
            latency_ms=simulated_latency_ms
        )

paper_engine = PaperTradingEngine()

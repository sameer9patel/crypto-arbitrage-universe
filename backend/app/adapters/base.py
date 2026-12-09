"""
Unified Exchange Adapter Interface and Normalized Data Models
Provides common abstractions for all crypto exchange integrations.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import List, Tuple, Dict, Optional, Any, Callable, Coroutine
import time

class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class OrderType(str, Enum):
    LIMIT_IOC = "LIMIT_IOC"   # Immediate or Cancel limit
    LIMIT_FOK = "LIMIT_FOK"   # Fill or Kill limit
    LIMIT = "LIMIT"           # Standard Limit
    MARKET = "MARKET"         # Emergency hedge/unwind only

class OrderStatus(str, Enum):
    NEW = "NEW"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"

@dataclass
class Ticker:
    symbol: str
    bid_price: float
    bid_qty: float
    ask_price: float
    ask_qty: float
    volume_24h_usd: float
    timestamp_ns: int # UTC nanoseconds

@dataclass
class OrderBook:
    symbol: str
    exchange: str
    bids: List[Tuple[float, float]] # [(price, size), ...] sorted desc
    asks: List[Tuple[float, float]] # [(price, size), ...] sorted asc
    timestamp_ns: int
    last_update_id: int = 0
    server_time_offset_ms: float = 0.0

    @property
    def best_bid(self) -> Optional[Tuple[float, float]]:
        return self.bids[0] if self.bids else None

    @property
    def best_ask(self) -> Optional[Tuple[float, float]]:
        return self.asks[0] if self.asks else None

    @property
    def mid_price(self) -> Optional[float]:
        if self.best_bid and self.best_ask:
            return (self.best_bid[0] + self.best_ask[0]) / 2.0
        return None

    def age_ms(self) -> float:
        """Returns age of this orderbook snapshot in milliseconds"""
        now_ns = time.time_ns()
        return max(0.0, (now_ns - self.timestamp_ns) / 1_000_000.0)

@dataclass
class Order:
    order_id: str
    client_order_id: str
    exchange: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    price: float
    quantity: float
    filled_quantity: float
    status: OrderStatus
    fee: float = 0.0
    fee_currency: str = "USDT"
    latency_ms: float = 0.0
    timestamp_ns: int = field(default_factory=time.time_ns)

@dataclass
class Balance:
    asset: str
    free: float
    locked: float
    total: float
    usd_value: float = 0.0
    timestamp_ns: int = field(default_factory=time.time_ns)

@dataclass
class FeeSchedule:
    symbol: str
    maker_fee_rate: float # e.g. 0.0008 (0.08%)
    taker_fee_rate: float # e.g. 0.0010 (0.10%)
    withdrawal_fee: float # fixed coin amount
    min_notional: float # min order value in quote
    price_precision: int # tick size precision
    qty_precision: int # step size precision
    min_qty: float
    max_qty: float

@dataclass
class RateLimitTracker:
    used_weight_1m: int = 0
    limit_1m: int = 1200
    last_updated: float = field(default_factory=time.time)
    
    def can_request(self, weight: int = 1) -> bool:
        # Preemptive backoff: throttle if usage exceeds 85% of limit
        return (self.used_weight_1m + weight) <= (self.limit_1m * 0.85)

    def record_usage(self, weight: int):
        self.used_weight_1m += weight

    def update_from_headers(self, used: Optional[int], limit: Optional[int] = None):
        if used is not None:
            self.used_weight_1m = used
        if limit is not None:
            self.limit_1m = limit
        self.last_updated = time.time()


class ExchangeAdapter(ABC):
    """
    Unified abstract interface for exchange connections.
    Wraps WebSocket market data streaming and authenticated REST operations.
    """
    name: str

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize connection pools, check clock skew, fetch fee schedules"""
        pass

    @abstractmethod
    async def connect_ws(self, on_orderbook_callback: Callable[[OrderBook], Coroutine[Any, Any, None]]) -> None:
        """Establish persistent WebSocket connection with auto-reconnect and snapshot resync"""
        pass

    @abstractmethod
    async def subscribe_orderbook(self, symbols: List[str]) -> None:
        """Subscribe to live L2 orderbook feeds for specified symbols"""
        pass

    @abstractmethod
    async def fetch_ticker(self, symbol: str) -> Ticker:
        """Fetch REST top of book ticker"""
        pass

    @abstractmethod
    async def fetch_orderbook(self, symbol: str, depth: int = 20) -> OrderBook:
        """Fetch REST L2 orderbook snapshot"""
        pass

    @abstractmethod
    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        type_: OrderType,
        qty: float,
        price: Optional[float] = None,
        client_order_id: Optional[str] = None
    ) -> Order:
        """Execute limit IOC/FOK or emergency market order with pre-signed payload"""
        pass

    @abstractmethod
    async def cancel_order(self, symbol: str, exchange_order_id: str) -> bool:
        """Cancel an open order"""
        pass

    @abstractmethod
    async def fetch_balance(self) -> Dict[str, Balance]:
        """Fetch all account balances"""
        pass

    @abstractmethod
    async def fetch_fees(self, symbol: str) -> FeeSchedule:
        """Fetch real-time maker/taker fee tiers, min notional, and precision"""
        pass

    @abstractmethod
    async def close(self) -> None:
        """Gracefully terminate all WebSockets and HTTP sessions"""
        pass

"""
Unified Symbol Normalization Mapping
Translates canonical symbols (e.g. BTC/USDT) to and from exchange-specific representations.
"""

from typing import Dict, Tuple

CANONICAL_TO_EXCHANGE: Dict[str, Dict[str, str]] = {
    "binance": {
        "BTC/USDT": "BTCUSDT",
        "ETH/USDT": "ETHUSDT",
        "SOL/USDT": "SOLUSDT",
        "BNB/USDT": "BNBUSDT",
        "XRP/USDT": "XRPUSDT",
        "DOGE/USDT": "DOGEUSDT",
        "ADA/USDT": "ADAUSDT",
        "AVAX/USDT": "AVAXUSDT",
    },
    "bybit": {
        "BTC/USDT": "BTCUSDT",
        "ETH/USDT": "ETHUSDT",
        "SOL/USDT": "SOLUSDT",
        "BNB/USDT": "BNBUSDT",
        "XRP/USDT": "XRPUSDT",
        "DOGE/USDT": "DOGEUSDT",
        "ADA/USDT": "ADAUSDT",
        "AVAX/USDT": "AVAXUSDT",
    },
    "okx": {
        "BTC/USDT": "BTC-USDT",
        "ETH/USDT": "ETH-USDT",
        "SOL/USDT": "SOL-USDT",
        "BNB/USDT": "BNB-USDT",
        "XRP/USDT": "XRP-USDT",
        "DOGE/USDT": "DOGE-USDT",
        "ADA/USDT": "ADA-USDT",
        "AVAX/USDT": "AVAX-USDT",
    },
    "kraken": {
        "BTC/USDT": "XBT/USDT",
        "ETH/USDT": "ETH/USDT",
        "SOL/USDT": "SOL/USDT",
        "BNB/USDT": "BNB/USDT",
        "XRP/USDT": "XRP/USDT",
        "DOGE/USDT": "XDG/USDT",
    }
}

class SymbolMapper:
    @staticmethod
    def to_exchange(canonical_symbol: str, exchange: str) -> str:
        exchange_lower = exchange.lower()
        mapping = CANONICAL_TO_EXCHANGE.get(exchange_lower, {})
        if canonical_symbol in mapping:
            return mapping[canonical_symbol]
        # Generic heuristic: remove slash or replace with dash
        if exchange_lower in ("binance", "bybit", "gateio"):
            return canonical_symbol.replace("/", "")
        elif exchange_lower in ("okx", "coinbase"):
            return canonical_symbol.replace("/", "-")
        return canonical_symbol

    @staticmethod
    def to_canonical(exchange_symbol: str, exchange: str) -> str:
        exchange_lower = exchange.lower()
        mapping = CANONICAL_TO_EXCHANGE.get(exchange_lower, {})
        for canonical, ex_sym in mapping.items():
            if ex_sym == exchange_symbol:
                return canonical
        # Reverse heuristic
        if "-" in exchange_symbol:
            return exchange_symbol.replace("-", "/")
        if exchange_symbol.endswith("USDT"):
            base = exchange_symbol[:-4]
            return f"{base}/USDT"
        if exchange_symbol.endswith("USDC"):
            base = exchange_symbol[:-4]
            return f"{base}/USDC"
        return exchange_symbol

    @staticmethod
    def split_pair(canonical_symbol: str) -> Tuple[str, str]:
        parts = canonical_symbol.split("/")
        if len(parts) == 2:
            return parts[0], parts[1]
        return canonical_symbol, "USDT"

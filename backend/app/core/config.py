"""
Crypto Arbitrage Universe - Production Configuration
Handles environment settings, risk thresholds, API credentials, and runtime parameters.
"""

from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field
import os

class Settings(BaseSettings):
    # App Information
    PROJECT_NAME: str = "Crypto Arbitrage Universe"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(default="development", description="development | staging | production")
    DEBUG: bool = False
    
    # Execution Mode: PAPER TRADING (Safe simulation) vs LIVE (Real execution)
    # Default to True for maximum safety - 2 weeks paper trading mandatory
    PAPER_TRADING: bool = Field(default=True, description="When True, simulates orders against live orderbooks")
    
    # Host & Ports
    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8010
    
    # Database
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./arbitrage.db",
        description="Async PostgreSQL or SQLite connection string"
    )
    
    # Redis
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL for orderbook snapshots and queues"
    )
    
    # Security
    JWT_SECRET_KEY: str = Field(
        default="arbitrage-super-secure-jwt-secret-key-change-in-production-2026",
        description="JWT signing key"
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    MASTER_ENCRYPTION_KEY: str = Field(
        default="MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE=", # 32-byte urlsafe base64 for AES-256
        description="Master encryption key for API keys at rest (AES-256-GCM)"
    )
    
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD_HASH: str = "$2b$12$e/8w8y01aJ5C9M3aAfe7UekdMvT1eS0Fw8mYnI0Q0UeW2XjGZ.L5C" # default "admin123"
    ADMIN_TOTP_SECRET: str = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP" # 32-char base32 seed (160 bits) for 2FA TOTP
    
    # Exchange Credentials (encrypted or injected via Vault / AWS Secrets Manager)
    BINANCE_API_KEY: Optional[str] = None
    BINANCE_API_SECRET: Optional[str] = None
    BINANCE_TESTNET: bool = False
    
    BYBIT_API_KEY: Optional[str] = None
    BYBIT_API_SECRET: Optional[str] = None
    BYBIT_TESTNET: bool = False
    
    OKX_API_KEY: Optional[str] = None
    OKX_API_SECRET: Optional[str] = None
    OKX_PASSPHRASE: Optional[str] = None
    
    # Arbitrage Parameters
    DEFAULT_SYMBOLS: List[str] = [
        "BTC/USDT",
        "ETH/USDT",
        "SOL/USDT",
        "BNB/USDT",
        "XRP/USDT",
        "DOGE/USDT",
        "ADA/USDT",
        "AVAX/USDT"
    ]
    
    MIN_NET_SPREAD_PCT: float = Field(default=0.15, description="Minimum net profit spread in percent (0.15%)")
    DEFAULT_TRADE_QTY_USD: float = Field(default=500.0, description="Default trade size per opportunity in USD")
    MIN_24H_VOLUME_USD: float = Field(default=5_000_000.0, description="Minimum 24h volume on both legs ($5M)")
    ORDERBOOK_STALENESS_MAX_MS: int = Field(default=500, description="Max allowed orderbook age in ms (500ms)")
    ADVERSE_MOVE_FLIP_CHECK_PCT: float = Field(default=0.05, description="Reject if 0.05% adverse move flips spread negative")
    DEPTH_RATIO_REQUIRED: float = Field(default=3.0, description="Required depth within 0.1% of mid relative to order size")
    
    # Risk Management Hard Limits
    MAX_POSITION_PER_SYMBOL_PCT: float = Field(default=2.0, description="Max position per symbol as % of total equity")
    MAX_EXPOSURE_PER_EXCHANGE_PCT: float = Field(default=30.0, description="Max exposure per exchange as % of total equity")
    MAX_DAILY_LOSS_PCT: float = Field(default=3.0, description="Max daily drawdown before full kill-switch triggered (3%)")
    MAX_OPEN_ORDERS: int = Field(default=20, description="Max concurrent open orders")
    MAX_SLIPPAGE_TOLERANCE_PCT: float = Field(default=0.30, description="Max slippage tolerance % before aborting order")
    MIN_BALANCE_BUFFER_PCT: float = Field(default=10.0, description="Reserve buffer of balance untouched for fees (10%)")
    BALANCE_RECONCILIATION_INTERVAL_SEC: int = 30
    BALANCE_MISMATCH_THRESHOLD_PCT: float = 1.0 # 1% mismatch triggers emergency halt
    CIRCUIT_BREAKER_PARTIAL_FILLS_THRESHOLD: int = 3 # 3 consecutive partial fills halts symbol
    CIRCUIT_BREAKER_PAUSE_SECONDS: int = 300 # 5 minutes pause
    
    # Notification Hooks
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_CHAT_ID: Optional[str] = None
    PAGERDUTY_ROUTING_KEY: Optional[str] = None
    
    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()

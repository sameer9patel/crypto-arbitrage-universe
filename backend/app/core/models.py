"""
Database models for Arbitrage Engine
Supports PostgreSQL (with TimescaleDB time-series compatibility) and SQLite.
"""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime, Text, Index
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()

def get_utc_now():
    return datetime.now(timezone.utc)

class OrderRecord(Base):
    __tablename__ = "orders"

    id = Column(String(64), primary_key=True)
    client_order_id = Column(String(64), index=True)
    exchange = Column(String(32), index=True)
    symbol = Column(String(32), index=True)
    side = Column(String(8)) # BUY, SELL
    order_type = Column(String(16)) # LIMIT_IOC, LIMIT_FOK, MARKET
    price = Column(Float)
    quantity = Column(Float)
    filled_qty = Column(Float, default=0.0)
    status = Column(String(24), index=True) # NEW, FILLED, PARTIALLY_FILLED, CANCELLED, REJECTED
    leg_number = Column(Integer) # 1 or 2
    pair_order_id = Column(String(64), index=True, nullable=True)
    fee = Column(Float, default=0.0)
    fee_currency = Column(String(16), default="USDT")
    latency_ms = Column(Float, default=0.0)
    is_paper = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=get_utc_now, index=True)
    updated_at = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)


class OpportunityRecord(Base):
    __tablename__ = "arbitrage_opportunities"

    id = Column(String(64), primary_key=True)
    symbol = Column(String(32), index=True)
    buy_exchange = Column(String(32), index=True)
    sell_exchange = Column(String(32), index=True)
    buy_price = Column(Float)
    sell_price = Column(Float)
    gross_spread_pct = Column(Float)
    net_spread_pct = Column(Float, index=True)
    trade_qty = Column(Float)
    estimated_slippage_pct = Column(Float)
    fees_total_pct = Column(Float)
    executable = Column(Boolean, default=False)
    execution_status = Column(String(32), default="DETECTED") # DETECTED, EXECUTED, SKIPPED_RISK, REJECTED
    reject_reason = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=get_utc_now, index=True)


class PnLRecord(Base):
    __tablename__ = "pnl_records"

    id = Column(String(64), primary_key=True)
    pair_id = Column(String(64), index=True)
    symbol = Column(String(32), index=True)
    buy_exchange = Column(String(32))
    sell_exchange = Column(String(32))
    qty = Column(Float)
    buy_fill_price = Column(Float)
    sell_fill_price = Column(Float)
    gross_pnl_usd = Column(Float)
    total_fees_usd = Column(Float)
    net_pnl_usd = Column(Float)
    net_pnl_pct = Column(Float)
    is_paper = Column(Boolean, default=True)
    execution_latency_ms = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=get_utc_now, index=True)


class BalanceRecord(Base):
    __tablename__ = "balances"

    id = Column(String(64), primary_key=True)
    exchange = Column(String(32), index=True)
    asset = Column(String(16), index=True)
    free = Column(Float)
    locked = Column(Float, default=0.0)
    total = Column(Float)
    usd_value = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=get_utc_now, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(64), primary_key=True)
    action = Column(String(64), index=True)
    actor = Column(String(64), index=True)
    ip_address = Column(String(64), nullable=True)
    details_json = Column(Text)
    timestamp = Column(DateTime, default=get_utc_now, index=True)


class RiskEventRecord(Base):
    __tablename__ = "risk_events"

    id = Column(String(64), primary_key=True)
    event_type = Column(String(32), index=True) # KILL_SWITCH, CIRCUIT_BREAKER, ORPHANED_LEG, BALANCE_MISMATCH
    severity = Column(String(16)) # INFO, WARNING, CRITICAL
    symbol = Column(String(32), nullable=True)
    message = Column(Text)
    timestamp = Column(DateTime, default=get_utc_now, index=True)


class DailyLedgerRecord(Base):
    __tablename__ = "daily_ledgers"

    date = Column(String(10), primary_key=True) # "YYYY-MM-DD"
    starting_equity_usd = Column(Float, default=100000.0)
    ending_equity_usd = Column(Float, default=100000.0)
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    gross_pnl_usd = Column(Float, default=0.0)
    total_fees_usd = Column(Float, default=0.0)
    net_pnl_usd = Column(Float, default=0.0)
    volume_usd = Column(Float, default=0.0)
    avg_latency_ms = Column(Float, default=0.0)
    summary_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=get_utc_now)
    updated_at = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)


class JournalEntryRecord(Base):
    __tablename__ = "trading_journal"

    id = Column(String(64), primary_key=True)
    trade_pair_id = Column(String(64), index=True)
    symbol = Column(String(32), index=True)
    buy_exchange = Column(String(32))
    sell_exchange = Column(String(32))
    qty = Column(Float)
    buy_price = Column(Float)
    sell_price = Column(Float)
    gross_spread_pct = Column(Float)
    net_spread_pct = Column(Float)
    slippage_pct = Column(Float, default=0.0)
    gross_pnl_usd = Column(Float)
    fees_usd = Column(Float)
    net_pnl_usd = Column(Float)
    latency_ms = Column(Float)
    outcome_tag = Column(String(32), index=True) # WIN_ARBITRAGE, SLIPPAGE_LOSS, ORPHAN_HEDGED, SCRATCH
    reflection_notes = Column(Text, nullable=True)
    system_analysis = Column(Text, nullable=True)
    tags = Column(String(128), default="#auto")
    timestamp = Column(DateTime, default=get_utc_now, index=True)


class ApiKeyRecord(Base):
    __tablename__ = "exchange_api_keys"

    id = Column(String(64), primary_key=True)
    exchange = Column(String(32), index=True) # binance, bybit, okx, kucoin, kraken, coinbase, gateio
    label = Column(String(64)) # e.g. "Primary Binance Spot Sub-Account"
    api_key_masked = Column(String(64)) # e.g. "vm39••••82ka"
    api_key_encrypted = Column(Text) # AES-256-GCM ciphertext
    api_secret_encrypted = Column(Text) # AES-256-GCM ciphertext
    passphrase_encrypted = Column(Text, nullable=True) # AES-256-GCM ciphertext (OKX/KuCoin)
    testnet = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    permissions = Column(String(64), default="SPOT_READ_ONLY")
    has_withdrawal = Column(Boolean, default=False) # STRICTLY FALSE
    ip_whitelist = Column(String(128), default="198.51.100.42/32")
    created_at = Column(DateTime, default=get_utc_now)
    updated_at = Column(DateTime, default=get_utc_now, onupdate=get_utc_now)
    last_rotated_at = Column(DateTime, default=get_utc_now)
    last_tested_at = Column(DateTime, nullable=True)
    status = Column(String(32), default="ACTIVE") # ACTIVE, VALIDATED, TESTING, ERROR


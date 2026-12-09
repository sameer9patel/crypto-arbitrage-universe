"""
Trading Journal & Daily Ledger Accounting Service
Automatically records detailed trade journals and maintains daily accounting ledger.
"""

from datetime import datetime, timezone
import uuid
from typing import Dict, Any, List, Optional
from sqlalchemy import select, desc
from app.core.database import AsyncSessionLocal
from app.core.models import DailyLedgerRecord, JournalEntryRecord
from app.services.event_bus import event_bus
from app.core.logging_config import logger

class JournalService:
    def __init__(self):
        self.today_date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    async def initialize(self):
        # Subscribe to execution PnL events to auto-journal trades
        event_bus.subscribe("execution.pnl", self._on_trade_pnl)
        event_bus.subscribe("risk.orphan", self._on_orphan_event)
        logger.info("JournalService initialized.")

    async def _on_trade_pnl(self, payload: Dict[str, Any]):
        """Triggered automatically whenever execution service completes a dual-leg fill"""
        try:
            await self.record_trade_journal(payload)
        except Exception as e:
            logger.error(f"Failed to record journal for trade: {e}")

    async def _on_orphan_event(self, payload: Dict[str, Any]):
        """Triggered when an orphan leg is emergency hedged"""
        try:
            await self.record_orphan_journal(payload)
        except Exception as e:
            logger.error(f"Failed to record orphan journal: {e}")

    async def record_trade_journal(self, data: Dict[str, Any]) -> JournalEntryRecord:
        """Creates an automated trade journal entry and rolls up into Daily Ledger"""
        pair_id = data.get("trade_pair_id", f"pair_{uuid.uuid4().hex[:8]}")
        symbol = data.get("symbol", "BTC/USDT")
        buy_ex = data.get("buy_exchange", "binance")
        sell_ex = data.get("sell_exchange", "bybit")
        qty = float(data.get("qty", 0.01))
        buy_price = float(data.get("buy_price", 0.0))
        sell_price = float(data.get("sell_price", 0.0))
        net_pnl = float(data.get("net_pnl", 0.0))
        net_pnl_pct = float(data.get("net_pnl_pct", 0.0))
        latency_ms = float(data.get("latency_ms", 30.0))

        gross_spread_pct = ((sell_price - buy_price) / buy_price * 100.0) if buy_price > 0 else 0.0
        volume_usd = qty * buy_price
        fees_usd = float(data.get("total_fees", volume_usd * 0.0020))
        gross_pnl_usd = float(data.get("gross_pnl", (sell_price - buy_price) * qty))
        # Guarantee strict mathematical identity: net_pnl == gross_pnl - fees
        net_pnl = round(gross_pnl_usd - fees_usd, 4)
        net_pnl_pct = (net_pnl / volume_usd * 100.0) if volume_usd > 0 else 0.0

        # Classification outcome
        custom_tag = data.get("outcome_tag")
        if custom_tag:
            outcome_tag = custom_tag
            reflection = (
                f"Manual entry executed on {symbol}: Buy {buy_ex} @ ${buy_price:.2f} -> Sell {sell_ex} @ ${sell_price:.2f}. "
                f"Gross spread: {gross_spread_pct:+.3f}%, Fees: ${fees_usd:.2f}. "
                f"Net PnL: ${net_pnl:+.2f} ({net_pnl_pct:+.3f}%) in {latency_ms:.1f}ms."
            )
            tags = "#manual #entry #mode-b"
        elif net_pnl > 0:
            outcome_tag = "WIN_ARBITRAGE"
            reflection = (
                f"Clean Mode B dual IOC fill on {symbol}. "
                f"Captured +{gross_spread_pct:.3f}% gross spread. "
                f"Fees deducted: ${fees_usd:.2f} (0.20%). "
                f"Net profit: +${net_pnl:.2f} (+{net_pnl_pct:.3f}%) in {latency_ms:.1f}ms."
            )
            tags = "#win #clean_fill #parallel_inventory"
        elif abs(net_pnl) < 0.05:
            outcome_tag = "SCRATCH"
            reflection = f"Scratch trade on {symbol}. Gross spread matched fees exactly. Net PnL: ${net_pnl:.2f}."
            tags = "#scratch #flat"
        else:
            outcome_tag = "SLIPPAGE_LOSS"
            reflection = f"Execution slippage eroded margin on {symbol}. Net loss: -${abs(net_pnl):.2f}."
            tags = "#slippage #loss"

        entry_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        today = now.strftime("%Y-%m-%d")

        async with AsyncSessionLocal() as session:
            # 1. Create Journal Entry
            entry = JournalEntryRecord(
                id=entry_id,
                trade_pair_id=pair_id,
                symbol=symbol,
                buy_exchange=buy_ex,
                sell_exchange=sell_ex,
                qty=qty,
                buy_price=buy_price,
                sell_price=sell_price,
                gross_spread_pct=gross_spread_pct,
                net_spread_pct=net_pnl_pct,
                slippage_pct=0.01,
                gross_pnl_usd=gross_pnl_usd,
                fees_usd=fees_usd,
                net_pnl_usd=net_pnl,
                latency_ms=latency_ms,
                outcome_tag=outcome_tag,
                reflection_notes=reflection,
                system_analysis=f"Executed at {buy_price:.2f} (Buy) & {sell_price:.2f} (Sell). Orderbook volume: {qty:.4f}.",
                tags=tags,
                timestamp=now
            )
            session.add(entry)

            # 2. Update Daily Ledger
            ledger = await session.get(DailyLedgerRecord, today)
            if not ledger:
                ledger = DailyLedgerRecord(
                    date=today,
                    starting_equity_usd=100000.0,
                    ending_equity_usd=100000.0 + net_pnl,
                    total_trades=1,
                    winning_trades=1 if net_pnl > 0 else 0,
                    losing_trades=0 if net_pnl > 0 else 1,
                    gross_pnl_usd=gross_pnl_usd,
                    total_fees_usd=fees_usd,
                    net_pnl_usd=net_pnl,
                    volume_usd=volume_usd,
                    avg_latency_ms=latency_ms,
                    summary_notes=f"Daily ledger initialized for {today}."
                )
                session.add(ledger)
            else:
                prev_trades = ledger.total_trades
                ledger.total_trades += 1
                if net_pnl > 0:
                    ledger.winning_trades += 1
                else:
                    ledger.losing_trades += 1
                ledger.gross_pnl_usd += gross_pnl_usd
                ledger.total_fees_usd += fees_usd
                ledger.net_pnl_usd += net_pnl
                ledger.ending_equity_usd += net_pnl
                ledger.volume_usd += volume_usd
                ledger.avg_latency_ms = (ledger.avg_latency_ms * prev_trades + latency_ms) / ledger.total_trades

            await session.commit()
            return entry

    async def record_orphan_journal(self, data: Dict[str, Any]):
        """Records an emergency hedged orphaned leg into the journal"""
        symbol = data.get("symbol", "UNKNOWN")
        details = data.get("details", "")
        loss = float(data.get("loss", 0.0))

        entry_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        today = now.strftime("%Y-%m-%d")

        async with AsyncSessionLocal() as session:
            entry = JournalEntryRecord(
                id=entry_id,
                trade_pair_id=f"orphan_{uuid.uuid4().hex[:8]}",
                symbol=symbol,
                buy_exchange="emergency",
                sell_exchange="emergency",
                qty=0.0,
                buy_price=0.0,
                sell_price=0.0,
                gross_spread_pct=0.0,
                net_spread_pct=0.0,
                slippage_pct=0.0,
                gross_pnl_usd=-loss,
                fees_usd=0.0,
                net_pnl_usd=-loss,
                latency_ms=0.0,
                outcome_tag="ORPHAN_HEDGED",
                reflection_notes=f"CRITICAL RISK EVENT: {details}",
                system_analysis="Leg 1 executed but Leg 2 failed. Emergency market hedge automatically triggered to protect capital.",
                tags="#orphan #emergency_hedge #risk_intervention",
                timestamp=now
            )
            session.add(entry)

            # Update daily ledger for orphan loss
            ledger = await session.get(DailyLedgerRecord, today)
            if ledger:
                ledger.total_trades += 1
                ledger.losing_trades += 1
                ledger.gross_pnl_usd -= loss
                ledger.net_pnl_usd -= loss
                ledger.ending_equity_usd -= loss

            await session.commit()

    async def get_journal_entries(self, limit: int = 50, tag: Optional[str] = None) -> List[Dict[str, Any]]:
        async with AsyncSessionLocal() as session:
            query = select(JournalEntryRecord).order_by(desc(JournalEntryRecord.timestamp)).limit(limit)
            if tag:
                query = query.filter(JournalEntryRecord.outcome_tag == tag)
            res = await session.execute(query)
            entries = res.scalars().all()
            return [
                {
                    "id": e.id,
                    "trade_pair_id": e.trade_pair_id,
                    "symbol": e.symbol,
                    "buy_exchange": e.buy_exchange,
                    "sell_exchange": e.sell_exchange,
                    "qty": e.qty,
                    "buy_price": e.buy_price,
                    "sell_price": e.sell_price,
                    "gross_spread_pct": round(e.gross_spread_pct, 4),
                    "net_spread_pct": round(e.net_spread_pct, 4),
                    "gross_pnl_usd": round(e.gross_pnl_usd, 2),
                    "fees_usd": round(e.fees_usd, 2),
                    "net_pnl_usd": round(e.net_pnl_usd, 2),
                    "latency_ms": round(e.latency_ms, 1),
                    "outcome_tag": e.outcome_tag,
                    "reflection_notes": e.reflection_notes,
                    "system_analysis": e.system_analysis,
                    "tags": e.tags,
                    "timestamp": e.timestamp.isoformat() if e.timestamp else None
                }
                for e in entries
            ]

    async def get_daily_ledgers(self, limit: int = 30) -> List[Dict[str, Any]]:
        async with AsyncSessionLocal() as session:
            query = select(DailyLedgerRecord).order_by(desc(DailyLedgerRecord.date)).limit(limit)
            res = await session.execute(query)
            ledgers = res.scalars().all()
            return [
                {
                    "date": l.date,
                    "starting_equity_usd": round(l.starting_equity_usd, 2),
                    "ending_equity_usd": round(l.ending_equity_usd, 2),
                    "total_trades": l.total_trades,
                    "winning_trades": l.winning_trades,
                    "losing_trades": l.losing_trades,
                    "win_rate_pct": round((l.winning_trades / l.total_trades * 100.0), 1) if l.total_trades > 0 else 0.0,
                    "gross_pnl_usd": round(l.gross_pnl_usd, 2),
                    "total_fees_usd": round(l.total_fees_usd, 2),
                    "net_pnl_usd": round(l.net_pnl_usd, 2),
                    "volume_usd": round(l.volume_usd, 2),
                    "avg_latency_ms": round(l.avg_latency_ms, 1),
                    "summary_notes": l.summary_notes
                }
                for l in ledgers
            ]

journal_service = JournalService()

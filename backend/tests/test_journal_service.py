import pytest
from app.services.journal_service import journal_service
from app.core.database import init_db

@pytest.mark.asyncio
async def test_journal_and_daily_ledger_record():
    await init_db()

    trade_data = {
        "trade_pair_id": "test_journal_pair_999",
        "symbol": "BTC/USDT",
        "buy_exchange": "binance",
        "sell_exchange": "bybit",
        "qty": 0.05,
        "buy_price": 67000.0,
        "sell_price": 67250.0,
        "net_pnl": 5.80,
        "net_pnl_pct": 0.173,
        "latency_ms": 28.4
    }

    entry = await journal_service.record_trade_journal(trade_data)
    assert entry.symbol == "BTC/USDT"
    assert entry.outcome_tag == "WIN_ARBITRAGE"
    assert entry.net_pnl_usd == 5.80
    assert "Clean Mode B dual IOC fill" in entry.reflection_notes

    # Check journal retrieval
    entries = await journal_service.get_journal_entries(limit=10)
    assert len(entries) > 0
    assert any(e["trade_pair_id"] == "test_journal_pair_999" for e in entries)

    # Check daily ledger retrieval
    ledgers = await journal_service.get_daily_ledgers(limit=10)
    assert len(ledgers) > 0
    today_ledger = ledgers[0]
    assert today_ledger["total_trades"] >= 1
    assert today_ledger["net_pnl_usd"] > 0

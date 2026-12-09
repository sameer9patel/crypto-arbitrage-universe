"""
Daily Ledger & Trading Journal API Routes
"""

from fastapi import APIRouter, Query, HTTPException, Response
from pydantic import BaseModel
from typing import Optional, List
import io
import csv
from app.services.journal_service import journal_service

router = APIRouter(prefix="/journal", tags=["Trading Journal & Daily Ledger"])

class AddNoteRequest(BaseModel):
    entry_id: str
    reflection_note: str

@router.get("/entries")
async def get_journal_entries(
    limit: int = Query(50, ge=1, le=200),
    tag: Optional[str] = Query(None, description="WIN_ARBITRAGE | SLIPPAGE_LOSS | ORPHAN_HEDGED | SCRATCH")
):
    """Returns chronologically ordered detailed trading journal records"""
    entries = await journal_service.get_journal_entries(limit=limit, tag=tag)
    return {
        "count": len(entries),
        "entries": entries
    }

@router.get("/daily-ledger")
async def get_daily_ledger(limit: int = Query(30, ge=1, le=100)):
    """Returns daily accounting ledgers with equity, gross/net PnL, fees, and win rate"""
    ledgers = await journal_service.get_daily_ledgers(limit=limit)
    return {
        "count": len(ledgers),
        "ledgers": ledgers
    }

@router.get("/export-csv")
async def export_ledger_csv():
    """Generates a downloadable CSV export of the daily accounting ledger"""
    ledgers = await journal_service.get_daily_ledgers(limit=365)
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Date", "Starting Equity ($)", "Ending Equity ($)", "Gross PnL ($)",
        "Fees Paid ($)", "Net PnL ($)", "Total Trades", "Winning Trades",
        "Win Rate (%)", "Volume Traded ($)", "Avg Latency (ms)", "Summary Notes"
    ])

    for l in ledgers:
        writer.writerow([
            l["date"], l["starting_equity_usd"], l["ending_equity_usd"],
            l["gross_pnl_usd"], l["total_fees_usd"], l["net_pnl_usd"],
            l["total_trades"], l["winning_trades"], l["win_rate_pct"],
            l["volume_usd"], l["avg_latency_ms"], l.get("summary_notes", "")
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=crypto_arbitrage_daily_ledger.csv"}
    )

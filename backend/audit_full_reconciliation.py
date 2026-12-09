import urllib.request
import json

BASE_URL = "http://127.0.0.1:8010/api/v1"

def api_get(path):
    req = urllib.request.Request(f"{BASE_URL}{path}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

print("=== 1. FETCH TODAY'S DAILY LEDGER ===")
ledger_data = api_get("/journal/daily-ledger?limit=1")
today_ledger = ledger_data["ledgers"][0]
print(f"Date:                {today_ledger['date']}")
print(f"Starting Equity:     ${today_ledger['starting_equity_usd']:.2f}")
print(f"Ending Equity:       ${today_ledger['ending_equity_usd']:.2f}")
print(f"Total Trades:        {today_ledger['total_trades']}")
print(f"Winning Trades:      {today_ledger['winning_trades']}")
print(f"Win Rate:            {today_ledger['win_rate_pct']}%")
print(f"Gross PnL:           ${today_ledger['gross_pnl_usd']:.2f}")
print(f"Total Fees:          ${today_ledger['total_fees_usd']:.2f}")
print(f"Net Realized PnL:    ${today_ledger['net_pnl_usd']:.2f}")
print(f"Total Volume:        ${today_ledger['volume_usd']:.2f}")

print("\n=== 2. INSPECT MOST RECENT TRADE JOURNAL ENTRY ===")
journal_data = api_get("/journal/entries?limit=50")
entries = journal_data["entries"]
clean_entries = [e for e in entries if e["buy_exchange"] != "emergency"]
sample_entry = clean_entries[0] if clean_entries else entries[0]

print(f"Journal ID:          {sample_entry['id']}")
print(f"Trade Pair ID:       {sample_entry['trade_pair_id']}")
print(f"Symbol:              {sample_entry['symbol']}")
print(f"Exchange Pair:       {sample_entry['buy_exchange']} (Buy) -> {sample_entry['sell_exchange']} (Sell)")
print(f"Execution Prices:    Buy @ ${sample_entry['buy_price']:.2f} | Sell @ ${sample_entry['sell_price']:.2f}")
print(f"Trade Quantity:      {sample_entry['qty']}")
print(f"Gross Spread:        +{sample_entry['gross_spread_pct']:.3f}%")
print(f"Gross PnL:           ${sample_entry['gross_pnl_usd']:.2f}")
print(f"Dual Taker Fees:     ${sample_entry['fees_usd']:.2f}")
print(f"Net Realized PnL:    ${sample_entry['net_pnl_usd']:.2f} ({sample_entry['net_spread_pct']:.3f}%)")
print(f"Outcome Tag:         {sample_entry['outcome_tag']}")
print(f"Timestamp:           {sample_entry['timestamp']}")
print(f"Reflection Analysis: {sample_entry['reflection_notes']}")

# Internal trade reconciliation
trade_pnl_matches = abs((sample_entry['gross_pnl_usd'] - sample_entry['fees_usd']) - sample_entry['net_pnl_usd']) < 0.05
print(f"Trade Internal PnL Formula (Gross - Fees == Net): {'PASS' if trade_pnl_matches else 'FAIL'}")

print("\n=== 3. AUDIT RECONCILIATION: LEDGER BALANCE VS REALIZED PnL ===")
# Ledger formula: Ending Equity == Starting Equity + Net Realized PnL
equity_reconciled = abs((today_ledger['starting_equity_usd'] + today_ledger['net_pnl_usd']) - today_ledger['ending_equity_usd']) < 0.01
pnl_formula_reconciled = abs((today_ledger['gross_pnl_usd'] - today_ledger['total_fees_usd']) - today_ledger['net_pnl_usd']) < 0.01

print(f"Ledger Equity Equation: Starting (${today_ledger['starting_equity_usd']:.2f}) + Net (${today_ledger['net_pnl_usd']:.2f}) == Ending (${today_ledger['ending_equity_usd']:.2f}) -> {'PASS' if equity_reconciled else 'FAIL'}")
print(f"Ledger PnL Equation:    Gross (${today_ledger['gross_pnl_usd']:.2f}) - Fees (${today_ledger['total_fees_usd']:.2f}) == Net (${today_ledger['net_pnl_usd']:.2f}) -> {'PASS' if pnl_formula_reconciled else 'FAIL'}")

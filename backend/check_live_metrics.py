import urllib.request
import json

def api_get(path):
    try:
        req = urllib.request.Request("http://127.0.0.1:8010/api/v1" + path)
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

spreads_data = api_get("/spreads/active")
risk = api_get("/risk/status")
ledger = api_get("/journal/daily-ledger?limit=1")
orphans = api_get("/orders/orphans")
entries = api_get("/journal/entries?limit=5")

print("=== ACTIVE SPREADS ===")
opps = spreads_data.get("opportunities", []) if isinstance(spreads_data, dict) else spreads_data
print(f"Total Active Opportunities: {len(opps)}")
for s in opps[:5]:
    sym = s.get("symbol")
    buy_ex = s.get("buy_exchange")
    sell_ex = s.get("sell_exchange")
    b_vwap = s.get("buy_vwap")
    s_vwap = s.get("sell_vwap")
    net_sp = s.get("net_spread_pct")
    exec_flag = s.get("executable")
    rej = s.get("rejection_reason")
    if exec_flag:
        print(f"  [EXECUTABLE] {sym}: Buy {buy_ex} @ ${b_vwap:.2f} -> Sell {sell_ex} @ ${s_vwap:.2f} | Net: {net_sp:+.3f}%")
    else:
        print(f"  [FILTERED]   {sym}: Buy {buy_ex} -> Sell {sell_ex} | Reason: {rej}")

print("\n=== RISK STATUS ===")
print(f"  Total Equity:          ${risk.get('total_equity', 0):.2f}")
print(f"  Kill-Switch Triggered: {risk.get('kill_switch_triggered')}")
print(f"  Open Orders:           {risk.get('open_orders_count')}")
print(f"  Daily Realized Loss:   ${risk.get('daily_realized_loss', 0):.2f}")
print(f"  Daily Max Loss Limit:  ${risk.get('max_daily_loss_limit', 0):.2f}")
print(f"  Max Position/Symbol:   ${risk.get('max_position_size_usd', 0):.2f}")
print(f"  Max Exchange Exposure: ${risk.get('max_exchange_exposure_usd', 0):.2f}")

print("\n=== DAILY LEDGER ===")
if ledger.get("ledgers"):
    l = ledger["ledgers"][0]
    print(f"  Total Trades:          {l.get('total_trades')}")
    print(f"  Winning Trades:        {l.get('winning_trades')}")
    print(f"  Losing Trades:         {l.get('losing_trades')}")
    print(f"  Win Rate:              {l.get('win_rate_pct')}%")
    print(f"  Gross PnL:             ${l.get('gross_pnl_usd', 0):.2f}")
    print(f"  Total Fees Paid:       ${l.get('total_fees_usd', 0):.2f}")
    print(f"  Net Realized PnL:      ${l.get('net_pnl_usd', 0):.2f}")
    print(f"  Ending Equity:         ${l.get('ending_equity_usd', 0):.2f}")

print("\n=== RECENT JOURNAL TRADES ===")
if entries.get("entries"):
    for e in entries["entries"][:4]:
        tag = e.get("outcome_tag")
        sym = e.get("symbol")
        b_ex = e.get("buy_exchange")
        s_ex = e.get("sell_exchange")
        pnl = e.get("net_pnl_usd", 0.0)
        pnl_pct = e.get("net_pnl_pct") or 0.0
        lat = e.get("execution_latency_ms") or 0.0
        ref = e.get("reflection_notes", "")
        print(f"  [{tag}] {sym} ({b_ex} -> {s_ex}) Net PnL: ${pnl:+.2f} ({pnl_pct:+.2f}%) | Latency: {lat:.1f}ms")
        print(f"     Notes: {ref}")

print("\n=== ORPHANED LEGS / EMERGENCY UNWINDS ===")
if isinstance(orphans, list):
    print(f"  Recorded Orphan Events: {len(orphans)}")
    for o in orphans[:3]:
        print(f"    - Symbol: {o.get('symbol')}, Leg: {o.get('orphaned_leg')}")
        print(f"      Details: {o.get('details')}")

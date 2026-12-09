import urllib.request
import json
import time

BASE_URL = "http://127.0.0.1:8010/api/v1"

def api_get(path):
    req = urllib.request.Request(f"{BASE_URL}{path}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

def api_post(path, data):
    payload = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(f"{BASE_URL}{path}", data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

print("=== STEP 1: CAPTURE PRE-TRADE LEDGER STATE ===")
pre_ledger_res = api_get("/journal/daily-ledger?limit=1")
pre_ledger = pre_ledger_res["ledgers"][0] if pre_ledger_res.get("ledgers") else {
    "total_trades": 0, "winning_trades": 0, "gross_pnl_usd": 0.0,
    "total_fees_usd": 0.0, "net_pnl_usd": 0.0, "volume_usd": 0.0
}
print(f"Pre-Trade Ledger: Trades={pre_ledger['total_trades']}, Gross=${pre_ledger['gross_pnl_usd']:.2f}, Fees=${pre_ledger['total_fees_usd']:.2f}, Net=${pre_ledger['net_pnl_usd']:.2f}")

print("\n=== STEP 2: EXECUTE CONTROLLED TEST ARBITRAGE TRADE ===")
trade_params = {
    "symbol": "BTC/USDT",
    "buy_exchange": "binance",
    "sell_exchange": "bybit",
    "target_qty": 0.01,
    "buy_price": 67000.0,
    "sell_price": 67250.0
}
print(f"Target Trade: {trade_params['target_qty']} {trade_params['symbol']} | Buy {trade_params['buy_exchange']} @ {trade_params['buy_price']} -> Sell {trade_params['sell_exchange']} @ {trade_params['sell_price']}")
exec_res = api_post("/orders/execute-test-trade", trade_params)
print("Execution Result Status:", exec_res.get("status"))
print("Trade Pair ID:", exec_res.get("trade_pair_id"))
print(f"Executed Net PnL: ${exec_res.get('net_pnl', 0):.2f} ({exec_res.get('net_pnl_pct', 0):.3f}%) | Latency: {exec_res.get('latency_ms', 0):.1f}ms")

# Allow async event handler to write to DB
time.sleep(0.5)

print("\n=== STEP 3: VERIFY NEWEST JOURNAL RECORD ===")
entries_res = api_get("/journal/entries?limit=1")
entry = entries_res["entries"][0]
print(f"Journal ID:       {entry['id']}")
print(f"Trade Pair ID:    {entry['trade_pair_id']}")
print(f"Symbol:           {entry['symbol']}")
print(f"Exchange Route:   {entry['buy_exchange']} -> {entry['sell_exchange']}")
print(f"Quantity:         {entry['qty']}")
print(f"Buy Price:        ${entry['buy_price']:.2f}")
print(f"Sell Price:       ${entry['sell_price']:.2f}")
print(f"Gross PnL:        ${entry['gross_pnl_usd']:.2f}")
print(f"Fees (Dual 0.2%): ${entry['fees_usd']:.2f}")
print(f"Net PnL:          ${entry['net_pnl_usd']:.2f}")
print(f"Outcome Tag:      {entry['outcome_tag']}")
print(f"Reflection Notes: {entry['reflection_notes']}")
print(f"Timestamp:        {entry['timestamp']}")

print("\n=== STEP 4: RECONCILE TRADE DELTAS AGAINST DAILY LEDGER ===")
post_ledger_res = api_get("/journal/daily-ledger?limit=1")
post_ledger = post_ledger_res["ledgers"][0]

delta_trades = post_ledger["total_trades"] - pre_ledger["total_trades"]
delta_gross  = round(post_ledger["gross_pnl_usd"] - pre_ledger["gross_pnl_usd"], 2)
delta_fees   = round(post_ledger["total_fees_usd"] - pre_ledger["total_fees_usd"], 2)
delta_net    = round(post_ledger["net_pnl_usd"] - pre_ledger["net_pnl_usd"], 2)
delta_volume = round(post_ledger["volume_usd"] - pre_ledger["volume_usd"], 2)

expected_gross  = round(entry["gross_pnl_usd"], 2)
expected_fees   = round(entry["fees_usd"], 2)
expected_net    = round(entry["net_pnl_usd"], 2)
expected_volume = round(trade_params["target_qty"] * trade_params["buy_price"], 2)

print(f"Metric        | Expected Delta | Ledger Actual Delta | Reconciled?")
print(f"------------- | -------------- | ------------------- | -----------")
print(f"Total Trades  | +1             | +{delta_trades:<18} | {'PASS' if delta_trades == 1 else 'FAIL'}")
print(f"Gross PnL     | +${expected_gross:<11.2f} | +${delta_gross:<17.2f} | {'PASS' if abs(delta_gross - expected_gross) < 0.01 else 'FAIL'}")
print(f"Total Fees    | +${expected_fees:<11.2f} | +${delta_fees:<17.2f} | {'PASS' if abs(delta_fees - expected_fees) <= 0.02 else 'FAIL'}")
print(f"Net Realized  | +${expected_net:<11.2f} | +${delta_net:<17.2f} | {'PASS' if abs(delta_net - expected_net) <= 0.02 else 'FAIL'}")
print(f"Volume Traded | +${expected_volume:<11.2f} | +${delta_volume:<17.2f} | {'PASS' if abs(delta_volume - expected_volume) <= 0.02 else 'FAIL'}")

reconciled = (
    delta_trades == 1 and
    abs(delta_gross - expected_gross) <= 0.02 and
    abs(delta_fees - expected_fees) <= 0.02 and
    abs(delta_net - expected_net) <= 0.02 and
    abs(delta_volume - expected_volume) <= 0.02
)

print(f"\nFINAL RECONCILIATION RESULT: {'100% RECONCILED (PERFECT MATCH)' if reconciled else 'RECONCILIATION MISMATCH'}")

import urllib.request
import json

# Manual execution without hardcoded prices takes live orderbook prices automatically!
payload = {
    "symbol": "BTC/USDT",
    "buy_exchange": "bybit",
    "sell_exchange": "binance",
    "target_qty": 0.001 # 0.001 BTC is $59.50, well within Bybit's $134.56 available USDT!
}
req = urllib.request.Request(
    "http://localhost:5175/api/v1/orders/execute-manual",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req) as resp:
    res = json.loads(resp.read().decode("utf-8"))
    print("Manual Trade Executed Status:", res.get("status"))
    if res.get("status") == "SUCCESS":
        print("  Trade Pair ID:", res.get("trade_pair_id"))
        print("  Symbol:", res.get("symbol"))
        print("  Buy:", f"{res.get('buy_exchange')} @ ${res.get('buy_price'):.2f}")
        print("  Sell:", f"{res.get('sell_exchange')} @ ${res.get('sell_price'):.2f}")
        print("  Net Realized PnL:", f"${res.get('net_pnl'):.2f} ({res.get('net_pnl_pct'):.3f}%)")
        print("  Latency:", f"{res.get('latency_ms'):.1f}ms")
    else:
        print("  Result:", res)

# Check Journal
req_j = urllib.request.Request("http://localhost:5175/api/v1/journal/entries?limit=1")
with urllib.request.urlopen(req_j) as resp_j:
    j = json.loads(resp_j.read().decode("utf-8"))["entries"][0]
    print("\nLatest Journal Entry:")
    print("  Symbol:", j.get("symbol"))
    print("  Outcome Tag:", j.get("outcome_tag"))
    print("  Net PnL:", f"${j.get('net_pnl_usd'):.2f}")
    print("  Reflection Notes:", j.get("reflection_notes"))

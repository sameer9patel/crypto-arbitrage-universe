import httpx

endpoints = [
    "/spreads/active",
    "/risk/status",
    "/balances",
    "/balances/skew",
    "/orders/pnl?limit=30",
    "/orders/orphans?limit=10",
    "/journal/daily-ledger?limit=30",
    "/journal/entries?limit=50",
    "/orders/mode",
    "/orderbook/binance/BTC%2FUSDT?depth=10",
    "/orderbook/bybit/BTC%2FUSDT?depth=10"
]

base_url = "http://127.0.0.1:8010/api/v1"

with httpx.Client(timeout=5.0) as client:
    for ep in endpoints:
        try:
            r = client.get(base_url + ep)
            print(f"[{r.status_code}] {ep}")
            if r.status_code != 200:
                print("  Error text:", r.text[:200])
        except Exception as e:
            print(f"[FAILED] {ep}: {e}")

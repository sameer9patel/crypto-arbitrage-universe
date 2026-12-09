import urllib.request
import json

def test_endpoint(url):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as resp:
        return resp.status, resp.headers.get_content_type(), resp.read().decode('utf-8')

# 1. Daily ledger endpoint
s1, ct1, b1 = test_endpoint('http://127.0.0.1:8010/api/v1/journal/daily-ledger?limit=1')
d1 = json.loads(b1)
print(f"1. LEDGER: status={s1}, content_type={ct1}")
print("   JSON Top Keys:", list(d1.keys()))
if d1.get("ledgers"):
    print("   Sample Ledger Item Keys:", list(d1["ledgers"][0].keys()))
    print("   Today Ledger Values:", {k: d1["ledgers"][0][k] for k in ["date", "starting_equity_usd", "ending_equity_usd", "total_trades", "winning_trades", "win_rate_pct", "net_pnl_usd", "total_fees_usd"]})

# 2. Journal entries endpoint
s2, ct2, b2 = test_endpoint('http://127.0.0.1:8010/api/v1/journal/entries?limit=1')
d2 = json.loads(b2)
print(f"\n2. JOURNAL: status={s2}, content_type={ct2}")
print("   JSON Top Keys:", list(d2.keys()))
if d2.get("entries"):
    print("   Sample Entry Keys:", list(d2["entries"][0].keys()))
    print("   Sample Entry Values:", {k: d2["entries"][0][k] for k in ["symbol", "buy_exchange", "sell_exchange", "buy_price", "sell_price", "qty", "outcome_tag", "net_pnl_usd", "fees_usd"]})

# 3. Non-existent filter tag behavior (Empty data verification)
s3, ct3, b3 = test_endpoint('http://127.0.0.1:8010/api/v1/journal/entries?tag=NON_EXISTENT_TAG')
d3 = json.loads(b3)
print(f"\n3. EMPTY FILTER: status={s3}, count={d3['count']}, entries_is_empty={len(d3['entries']) == 0}")

# 4. CSV export endpoint
s4, ct4, b4 = test_endpoint('http://127.0.0.1:8010/api/v1/journal/export-csv')
print(f"\n4. CSV EXPORT: status={s4}, content_type={ct4}")
lines = b4.strip().splitlines()
print(f"   CSV Total Lines: {len(lines)}")
print("   CSV Header:", lines[0] if lines else "")
if len(lines) > 1:
    print("   CSV Row 1:", lines[1])

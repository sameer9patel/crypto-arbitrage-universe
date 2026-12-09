import httpx
import json
import time

BASE_URL = "http://127.0.0.1:8010/api/v1"

def test_auto_mode_flow():
    with httpx.Client(timeout=10.0) as client:
        print("=== 1. Checking GET /api/v1/orders/mode ===")
        r = client.get(f"{BASE_URL}/orders/mode")
        print(f"Status: {r.status_code}")
        print(json.dumps(r.json(), indent=2))
        assert r.status_code == 200

        print("\n=== 2. Testing switch to MANUAL Mode: POST /api/v1/orders/mode ===")
        r_manual = client.post(f"{BASE_URL}/orders/mode", json={"auto_mode": False})
        print(f"Status: {r_manual.status_code}")
        print(json.dumps(r_manual.json(), indent=2))
        assert r_manual.status_code == 200
        assert r_manual.json()["auto_mode"] is False
        assert r_manual.json()["mode"] == "MANUAL"

        # Wait a moment to ensure market data orderbooks have collected ticks
        time.sleep(1)

        print("\n=== 3. Testing switch to AUTO Mode: POST /api/v1/orders/mode ===")
        print("Turning AUTO MODE ON (Expecting immediate trade execution)...")
        r_auto = client.post(f"{BASE_URL}/orders/mode", json={"auto_mode": True})
        print(f"Status: {r_auto.status_code}")
        print(json.dumps(r_auto.json(), indent=2))
        assert r_auto.status_code == 200
        assert r_auto.json()["auto_mode"] is True
        assert r_auto.json()["mode"] == "AUTO"

        # Give a short moment for background continuous loop to execute further trades
        print("\nWaiting 2.5 seconds for auto-trading loop to execute...")
        time.sleep(2.5)

        print("\n=== 4. Checking Journal Entries after AUTO Mode Trigger ===")
        r_journal = client.get(f"{BASE_URL}/journal/entries")
        journal_data = r_journal.json()
        print(f"Journal Entries Count: {journal_data.get('count')}")
        if journal_data.get("entries"):
            print("\nLatest 2 Trades from Journal:")
            for t in journal_data["entries"][:2]:
                print(f" - Trade ID {t.get('id')} | {t.get('symbol')} | {t.get('buy_exchange')} -> {t.get('sell_exchange')} | Net PnL: ${t.get('net_pnl_usd')} | Outcome: {t.get('outcome_tag')}")

        print("\n=== 5. Checking Daily Ledger Reconciliation ===")
        r_ledger = client.get(f"{BASE_URL}/journal/daily-ledger")
        ledger_data = r_ledger.json()
        print(f"Ledger Records Count: {ledger_data.get('count')}")
        if ledger_data.get("ledgers"):
            today_ledger = ledger_data["ledgers"][0]
            print(f"Date: {today_ledger.get('date')}")
            print(f"Total Trades: {today_ledger.get('total_trades')}")
            print(f"Winning Trades: {today_ledger.get('winning_trades')}")
            print(f"Starting Equity: ${today_ledger.get('starting_equity_usd')}")
            print(f"Ending Equity: ${today_ledger.get('ending_equity_usd')}")
            print(f"Net Realized PnL: ${today_ledger.get('net_pnl_usd')}")
            print(f"Total Fees: ${today_ledger.get('total_fees_usd')}")

        print("\n=== AUTO MODE VERIFICATION COMPLETE: SUCCESS ===")

if __name__ == "__main__":
    test_auto_mode_flow()

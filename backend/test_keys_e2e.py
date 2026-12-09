import urllib.request
import json
import pyotp

totp_code = pyotp.TOTP("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP").now()

# 1. Add Binance Key
payload = {
    "exchange": "binance",
    "label": "Binance Primary Spot HFT",
    "api_key": "vm39Kx90LPa4301K99",
    "api_secret": "sec99824Ka90184LKa01",
    "testnet": False,
    "has_withdrawal": False,
    "totp_code": totp_code,
    "ip_whitelist": "198.51.100.42/32"
}
req = urllib.request.Request(
    "http://localhost:5175/api/v1/keys",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req) as resp:
    res = json.loads(resp.read().decode("utf-8"))
    print("Add Key Response:", res.get("success"), res.get("message"))
    key_id = res["key"]["id"]
    print("Masked Key:", res["key"]["api_key_masked"])
    print("Permissions:", res["key"]["permissions"])
    print("Rotation remaining:", res["key"]["days_until_rotation"], "days")

# 2. Test Connection
test_req = urllib.request.Request(
    f"http://localhost:5175/api/v1/keys/{key_id}/test",
    method="POST"
)
with urllib.request.urlopen(test_req) as resp:
    test_res = json.loads(resp.read().decode("utf-8"))
    print("Test Ping Status:", test_res.get("status"))
    print("Latency:", f"{test_res.get('latency_ms')}ms")
    print("Withdrawals Status:", test_res.get("withdrawal_permission_status"))

# 3. List Keys
list_req = urllib.request.Request("http://localhost:5175/api/v1/keys")
with urllib.request.urlopen(list_req) as resp:
    keys = json.loads(resp.read().decode("utf-8"))
    print("Total configured keys:", keys.get("count"))

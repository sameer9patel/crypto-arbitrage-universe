import pytest
import pyotp
from httpx import AsyncClient, ASGITransport
from app.api.main import app
from app.core.config import settings
from app.core.security import vault, mask_api_key

@pytest.mark.asyncio
async def test_supported_exchanges():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/keys/supported-exchanges")
        assert resp.status_code == 200
        data = resp.json()
        assert "supported_exchanges" in data
        exchange_ids = [e["id"] for e in data["supported_exchanges"]]
        assert "binance" in exchange_ids
        assert "bybit" in exchange_ids
        assert "okx" in exchange_ids
        assert data["static_egress_ip"] == "198.51.100.42"


@pytest.mark.asyncio
async def test_add_key_rejects_withdrawal_permission():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        totp_code = pyotp.TOTP(settings.ADMIN_TOTP_SECRET).now()
        payload = {
            "exchange": "binance",
            "label": "Insecure Withdrawal Key",
            "api_key": "sample_binance_key_12345",
            "api_secret": "sample_binance_secret_67890",
            "has_withdrawal": True, # VIOLATION
            "totp_code": totp_code
        }
        resp = await client.post("/api/v1/keys", json=payload)
        assert resp.status_code == 400
        assert "CRITICAL SECURITY VIOLATION" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_add_key_requires_valid_totp():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "exchange": "binance",
            "label": "Test Key No 2FA",
            "api_key": "sample_binance_key_12345",
            "api_secret": "sample_binance_secret_67890",
            "has_withdrawal": False,
            "totp_code": "000000" # Invalid
        }
        resp = await client.post("/api/v1/keys", json=payload)
        assert resp.status_code == 401
        assert "Invalid 2FA TOTP" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_add_and_manage_api_key():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        totp_code = pyotp.TOTP(settings.ADMIN_TOTP_SECRET).now()
        raw_key = "binance_prod_live_key_9999"
        raw_secret = "binance_prod_ultra_secret_8888"

        payload = {
            "exchange": "binance",
            "label": "Binance Main Spot Account",
            "api_key": raw_key,
            "api_secret": raw_secret,
            "testnet": False,
            "has_withdrawal": False,
            "totp_code": totp_code,
            "ip_whitelist": "198.51.100.42/32"
        }
        resp = await client.post("/api/v1/keys", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["success"] is True
        key_info = data["key"]
        key_id = key_info["id"]

        # Plaintext secret MUST NOT be in response
        assert "api_secret" not in key_info
        assert raw_secret not in str(key_info)
        # Key must be masked
        assert key_info["api_key_masked"] == mask_api_key(raw_key)
        assert key_info["permissions"] == "SPOT_READ_ONLY"
        assert key_info["has_withdrawal"] is False

        # Test listing
        list_resp = await client.get("/api/v1/keys")
        assert list_resp.status_code == 200
        keys_list = list_resp.json()["keys"]
        assert any(k["id"] == key_id for k in keys_list)

        # Test connection test
        test_resp = await client.post(f"/api/v1/keys/{key_id}/test")
        assert test_resp.status_code == 200
        test_data = test_resp.json()
        assert test_data["success"] is True
        assert test_data["status"] == "VALIDATED"
        assert "SPOT_TRADING" in test_data["verified_permissions"]

        # Test toggle
        toggle_resp = await client.patch(f"/api/v1/keys/{key_id}/toggle")
        assert toggle_resp.status_code == 200
        assert toggle_resp.json()["is_active"] is False

        # Test delete with TOTP
        del_totp = pyotp.TOTP(settings.ADMIN_TOTP_SECRET).now()
        del_resp = await client.request("DELETE", f"/api/v1/keys/{key_id}", json={"totp_code": del_totp})
        assert del_resp.status_code == 200
        assert del_resp.json()["success"] is True

        # Verify deletion
        list_resp2 = await client.get("/api/v1/keys")
        assert not any(k["id"] == key_id for k in list_resp2.json()["keys"])

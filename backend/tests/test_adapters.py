import pytest
from app.adapters.symbol_mapper import SymbolMapper
from app.adapters.base import RateLimitTracker
from app.core.security import vault, redact_sensitive_str, redact_dict

def test_symbol_mapper():
    assert SymbolMapper.to_exchange("BTC/USDT", "binance") == "BTCUSDT"
    assert SymbolMapper.to_exchange("BTC/USDT", "bybit") == "BTCUSDT"
    assert SymbolMapper.to_exchange("BTC/USDT", "okx") == "BTC-USDT"

    assert SymbolMapper.to_canonical("BTCUSDT", "binance") == "BTC/USDT"
    assert SymbolMapper.to_canonical("BTC-USDT", "okx") == "BTC/USDT"

def test_rate_limit_tracker():
    tracker = RateLimitTracker(limit_1m=1200)
    # 85% of 1200 = 1020
    tracker.used_weight_1m = 500
    assert tracker.can_request(weight=10) is True

    tracker.used_weight_1m = 1050
    assert tracker.can_request(weight=10) is False # Proactively backs off BEFORE 429

def test_aes_256_gcm_vault_encryption():
    secret_key = "prod_api_secret_998877665544332211"
    encrypted = vault.encrypt(secret_key)
    assert encrypted != secret_key

    decrypted = vault.decrypt(encrypted)
    assert decrypted == secret_key

def test_sensitive_log_redaction():
    log_line = "Submitting order with api_key=xyz987654321 and secret=superSecretValue"
    redacted = redact_sensitive_str(log_line)
    assert "xyz987654321" not in redacted
    assert "superSecretValue" not in redacted
    assert "[REDACTED]" in redacted

    data = {"user": "trader", "api_key": "mySecretKey123", "meta": {"token": "bearerABC"}}
    redacted_d = redact_dict(data)
    assert redacted_d["api_key"] == "[REDACTED]"
    assert redacted_d["meta"]["token"] == "[REDACTED]"

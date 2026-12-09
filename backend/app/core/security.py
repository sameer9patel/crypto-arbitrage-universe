"""
Security Module:
- AES-256-GCM key encryption at rest
- Sensitive credential redaction
- JWT Auth (Access / Refresh tokens)
- TOTP 2-Factor Authentication
"""

import base64
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import jwt
import pyotp
import bcrypt
from app.core.config import settings

class KeyVault:
    """
    Encrypts and decrypts exchange API credentials at rest using AES-256-GCM.
    Includes 12-byte random IV/nonce per encryption call.
    """
    def __init__(self, master_key_b64: Optional[str] = None):
        key_str = master_key_b64 or settings.MASTER_ENCRYPTION_KEY
        try:
            self._key = base64.urlsafe_b64decode(key_str)
            if len(self._key) not in (16, 24, 32):
                raise ValueError("Invalid AES key length")
        except Exception:
            # Fallback to deterministic 32-byte hash if key is arbitrary string
            import hashlib
            self._key = hashlib.sha256(key_str.encode()).digest()
        self.aesgcm = AESGCM(self._key)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext string, return base64 encoded nonce + ciphertext + tag"""
        if not plaintext:
            return ""
        nonce = os.urandom(12) # Standard 96-bit nonce for GCM
        ciphertext = self.aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
        combined = nonce + ciphertext
        return base64.urlsafe_b64encode(combined).decode('utf-8')

    def decrypt(self, encrypted_b64: str) -> str:
        """Decrypt base64 encoded ciphertext, return plaintext string"""
        if not encrypted_b64:
            return ""
        try:
            raw = base64.urlsafe_b64decode(encrypted_b64.encode('utf-8'))
            nonce = raw[:12]
            ciphertext = raw[12:]
            plaintext = self.aesgcm.decrypt(nonce, ciphertext, None)
            return plaintext.decode('utf-8')
        except Exception as e:
            raise ValueError(f"Decryption failed: corrupted key or invalid token: {str(e)}")

# Global vault instance
vault = KeyVault()


# ================= SENSITIVE LOG REDACTION =================
REDACTION_PATTERNS = [
    re.compile(r'(api[-_]?key|secret|password|token|authorization|passphrase)["\']?\s*[:=]\s*["\']?([^"\',\s]+)', re.IGNORECASE),
    re.compile(r'(Bearer\s+)([A-Za-z0-9_\-\.]+)', re.IGNORECASE),
]

def redact_sensitive_str(text: str) -> str:
    """Masks API keys, secrets, tokens in log strings"""
    if not isinstance(text, str):
        return text
    result = text
    for pattern in REDACTION_PATTERNS:
        result = pattern.sub(r'\1: [REDACTED]', result)
    return result

def redact_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively redacts dictionary keys containing sensitive names"""
    redacted = {}
    sensitive_keys = {'api_key', 'apikey', 'secret', 'api_secret', 'password', 'token', 'passphrase', 'private_key'}
    for k, v in data.items():
        if any(s in k.lower() for s in sensitive_keys):
            redacted[k] = "[REDACTED]"
        elif isinstance(v, dict):
            redacted[k] = redact_dict(v)
        elif isinstance(v, list):
            redacted[k] = [redact_dict(item) if isinstance(item, dict) else item for item in v]
        else:
            redacted[k] = v
    return redacted

def mask_api_key(key: str) -> str:
    """Masks an API key to first 4 and last 4 characters for safe UI display"""
    if not key:
        return ""
    if len(key) <= 8:
        return "••••••••"
    return f"{key[:4]}••••{key[-4:]}"



# ================= JWT AUTHENTICATION =================
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None


# ================= PASSWORD HASHING =================
def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False

def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(12)
    return bcrypt.hashpw(plain_password.encode('utf-8'), salt).decode('utf-8')


# ================= 2FA TOTP VERIFICATION =================
def verify_totp(token: str, secret: Optional[str] = None) -> bool:
    """Verifies a 6-digit TOTP code against secret with 1-step window leeway"""
    totp_secret = secret or settings.ADMIN_TOTP_SECRET
    totp = pyotp.TOTP(totp_secret)
    return totp.verify(token, valid_window=1)

def get_totp_uri(username: str, secret: Optional[str] = None) -> str:
    """Generates an otpauth:// URI for Google Authenticator / Authy"""
    totp_secret = secret or settings.ADMIN_TOTP_SECRET
    totp = pyotp.TOTP(totp_secret)
    return totp.provisioning_uri(name=username, issuer_name="Crypto Arbitrage Universe")

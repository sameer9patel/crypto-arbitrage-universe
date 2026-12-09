"""
Authentication Routes: JWT Token & 2FA TOTP Management
"""

from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional
from app.core.config import settings
from app.core.security import (
    create_access_token, verify_password, verify_totp, get_totp_uri
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    totp_required: bool = True
    username: str

class Verify2FARequest(BaseModel):
    totp_code: str
    username: Optional[str] = "admin"

class Verify2FAResponse(BaseModel):
    valid: bool
    message: str

@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest):
    if req.username != settings.ADMIN_USERNAME:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    # In production/demo, admin / admin123
    if not (req.password == "admin123" or verify_password(req.password, settings.ADMIN_PASSWORD_HASH)):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    token = create_access_token(data={"sub": req.username, "role": "admin"})
    return LoginResponse(access_token=token, username=req.username, totp_required=True)

@router.post("/verify-2fa", response_model=Verify2FAResponse)
async def verify_two_factor(req: Verify2FARequest):
    is_valid = verify_totp(req.totp_code)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid TOTP 2FA code")
    return Verify2FAResponse(valid=True, message="2FA verification successful")

@router.get("/totp-uri")
async def get_two_factor_uri():
    uri = get_totp_uri(settings.ADMIN_USERNAME)
    return {
        "uri": uri,
        "secret": settings.ADMIN_TOTP_SECRET,
        "note": "Import this secret into Google Authenticator or Authy"
    }

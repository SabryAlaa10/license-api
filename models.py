"""
Pydantic models for request/response validation
"""
from pydantic import BaseModel
from typing import Optional


class GenerateKeyRequest(BaseModel):
    """Request to generate a new license key"""
    duration_days: int = 30  # Default 30 days
    custom_key: Optional[str] = None  # Optional custom key


class LoginRequest(BaseModel):
    """Login request with key and HWID"""
    key: str
    hwid: str


class FreezeRequest(BaseModel):
    """Request to freeze/unfreeze a key"""
    freeze: bool = True


class LicenseResponse(BaseModel):
    """License information response"""
    success: bool
    key: Optional[str] = None
    duration_days: Optional[int] = None
    error: Optional[str] = None


class StatusResponse(BaseModel):
    """Status check response"""
    success: bool
    activated: Optional[bool] = None
    remaining_days: Optional[int] = None
    remaining_hours: Optional[int] = None
    is_expired: Optional[bool] = None
    error: Optional[str] = None

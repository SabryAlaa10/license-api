"""
License Launcher - FastAPI Backend
Simple API for license key management
"""
import secrets
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from models import GenerateKeyRequest, LoginRequest, FreezeRequest
from database import (
    create_license,
    activate_license,
    get_remaining_time,
    freeze_license,
    delete_license,
    get_all_licenses,
    reset_hwid
)

from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title="License Launcher API",
    description="API for managing license keys",
    version="1.0.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Allow CORS for all origins (for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def generate_key() -> str:
    """Generate a random license key"""
    # Format: XXXX-XXXX-XXXX-XXXX
    parts = [secrets.token_hex(2).upper() for _ in range(4)]
    return "-".join(parts)


@app.get("/")
def root():
    """API root endpoint"""
    return {"message": "License Launcher API", "version": "1.0.0"}


@app.post("/generate_key")
def api_generate_key(request: GenerateKeyRequest):
    """Generate a new license key"""
    key = request.custom_key or generate_key()
    result = create_license(key, request.duration_days)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@app.post("/login")
def api_login(request: LoginRequest):
    """Login with key and HWID"""
    result = activate_license(request.key, request.hwid)
    
    if not result["success"]:
        raise HTTPException(status_code=401, detail=result["error"])
    
    return result


@app.get("/check_status/{key}")
def api_check_status(key: str):
    """Check remaining time for a license"""
    result = get_remaining_time(key)
    
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@app.post("/freeze_key/{key}")
def api_freeze_key(key: str, request: FreezeRequest):
    """Freeze or unfreeze a license"""
    result = freeze_license(key, request.freeze)
    
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@app.delete("/delete_key/{key}")
def api_delete_key(key: str):
    """Delete a license"""
    result = delete_license(key)
    
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@app.get("/licenses")
def api_get_all_licenses():
    """Get all licenses (admin endpoint)"""
    return {"licenses": get_all_licenses()}


@app.post("/reset_hwid/{key}")
def api_reset_hwid(key: str):
    """Reset HWID for a license - allows using on new device"""
    result = reset_hwid(key)
    
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

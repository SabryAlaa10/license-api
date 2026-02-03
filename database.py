"""
Database setup and operations for License Launcher
Using SQLite for simplicity
"""
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

# Database file path
DB_PATH = Path(__file__).parent / "licenses.db"


def get_connection():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with required tables"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS licenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            hwid TEXT,
            duration_days INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            activated_at DATETIME,
            expires_at DATETIME,
            is_frozen BOOLEAN DEFAULT 0,
            is_active BOOLEAN DEFAULT 1
        )
    """)
    
    conn.commit()
    conn.close()


def create_license(key: str, duration_days: int) -> dict:
    """Create a new license key"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO licenses (key, duration_days) VALUES (?, ?)",
            (key, duration_days)
        )
        conn.commit()
        return {"success": True, "key": key, "duration_days": duration_days}
    except sqlite3.IntegrityError:
        return {"success": False, "error": "Key already exists"}
    finally:
        conn.close()


def get_license(key: str) -> dict | None:
    """Get license by key"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM licenses WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def activate_license(key: str, hwid: str) -> dict:
    """Activate license and bind to HWID"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get the license first
    license_data = get_license(key)
    
    if not license_data:
        conn.close()
        return {"success": False, "error": "Invalid key"}
    
    if not license_data["is_active"]:
        conn.close()
        return {"success": False, "error": "License is deactivated"}
    
    if license_data["is_frozen"]:
        conn.close()
        return {"success": False, "error": "License is frozen"}
    
    # Check HWID
    if license_data["hwid"] and license_data["hwid"] != hwid:
        conn.close()
        return {"success": False, "error": "License is bound to another device"}
    
    # If not activated yet, activate it
    if not license_data["activated_at"]:
        activated_at = datetime.now()
        expires_at = activated_at + timedelta(days=license_data["duration_days"])
        
        cursor.execute("""
            UPDATE licenses 
            SET hwid = ?, activated_at = ?, expires_at = ?
            WHERE key = ?
        """, (hwid, activated_at, expires_at, key))
        conn.commit()
        
        license_data["hwid"] = hwid
        license_data["activated_at"] = activated_at.isoformat()
        license_data["expires_at"] = expires_at.isoformat()
    
    conn.close()
    
    # Check if expired
    if license_data["expires_at"]:
        expires_at = datetime.fromisoformat(license_data["expires_at"])
        if datetime.now() > expires_at:
            return {"success": False, "error": "License has expired"}
    
    return {"success": True, "license": license_data}


def get_remaining_time(key: str) -> dict:
    """Get remaining time for a license"""
    license_data = get_license(key)
    
    if not license_data:
        return {"success": False, "error": "Invalid key"}
    
    if not license_data["expires_at"]:
        return {
            "success": True,
            "activated": False,
            "remaining_days": license_data["duration_days"]
        }
    
    expires_at = datetime.fromisoformat(license_data["expires_at"])
    remaining = expires_at - datetime.now()
    
    return {
        "success": True,
        "activated": True,
        "remaining_days": max(0, remaining.days),
        "remaining_hours": max(0, remaining.seconds // 3600),
        "is_expired": remaining.total_seconds() <= 0
    }


def freeze_license(key: str, freeze: bool = True) -> dict:
    """Freeze or unfreeze a license"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        "UPDATE licenses SET is_frozen = ? WHERE key = ?",
        (1 if freeze else 0, key)
    )
    
    if cursor.rowcount == 0:
        conn.close()
        return {"success": False, "error": "Key not found"}
    
    conn.commit()
    conn.close()
    return {"success": True, "frozen": freeze}


def delete_license(key: str) -> dict:
    """Delete a license"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM licenses WHERE key = ?", (key,))
    
    if cursor.rowcount == 0:
        conn.close()
        return {"success": False, "error": "Key not found"}
    
    conn.commit()
    conn.close()
    return {"success": True}


def reset_hwid(key: str) -> dict:
    """Reset HWID for a license - allows using the key on a new device"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if key exists
    license_data = get_license(key)
    if not license_data:
        conn.close()
        return {"success": False, "error": "Key not found"}
    
    # Reset HWID
    cursor.execute(
        "UPDATE licenses SET hwid = NULL WHERE key = ?",
        (key,)
    )
    
    conn.commit()
    conn.close()
    return {"success": True, "message": "HWID reset successfully"}


def get_all_licenses() -> list:
    """Get all licenses"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM licenses ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


# Initialize database on import
init_db()

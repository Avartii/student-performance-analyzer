"""
Database and Persistence Layer for Student Performance Analyzer.
Uses SQLite for user accounts, role permissions, password hashes,
security audit logs, password reset tokens, and system configuration.
"""

import sqlite3
import os
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "edumetrics.db")

def get_db_connection() -> sqlite3.Connection:
    """Get SQLite database connection with Row factory."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

PBKDF2_ITERATIONS = 600_000
LEGACY_SALT = "edumetrics_prod_salt_2026"

def hash_password(password: str) -> str:
    """Hash a password with PBKDF2-HMAC-SHA256 and a random salt per user."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"

def is_legacy_hash(stored_hash: str) -> bool:
    """True for hashes made before PBKDF2 (single SHA-256 with one shared salt)."""
    return not stored_hash.startswith("pbkdf2_sha256$")

def verify_password(password: str, stored_hash: str) -> bool:
    """Check a password against a stored hash in constant time."""
    if is_legacy_hash(stored_hash):
        candidate = hashlib.sha256((password + LEGACY_SALT).encode("utf-8")).hexdigest()
        return hmac.compare_digest(candidate, stored_hash)
    _, iterations, salt, expected = stored_hash.split("$")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations))
    return hmac.compare_digest(digest.hex(), expected)

def init_database() -> None:
    """Initialize database tables and seed initial administrator if empty."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        student_id TEXT,
        created_at TEXT NOT NULL,
        last_login TEXT
    )
    """)
    
    # 2. Security Incident Logs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS security_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT UNIQUE NOT NULL,
        timestamp TEXT NOT NULL,
        username TEXT NOT NULL,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        role TEXT NOT NULL,
        ip_address TEXT NOT NULL,
        event_type TEXT NOT NULL,
        status TEXT NOT NULL,
        details TEXT,
        html_preview TEXT
    )
    """)
    
    # 3. System Configuration Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_config (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)
    
    # 4. Password Resets Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS password_resets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT NOT NULL,
        reset_token TEXT NOT NULL,
        expires_at TEXT NOT NULL,
        used INTEGER DEFAULT 0
    )
    """)
    
    conn.commit()
    
    # Seed default users if empty
    cursor.execute("SELECT COUNT(*) as count FROM users")
    if cursor.fetchone()['count'] == 0:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        seed_users = [
            ("teacher", hash_password("admin123"), "teacher", "Prof. Anderson", "faculty.anderson@edumetrics-school.edu", None, now_str),
            ("admin", hash_password("admin123"), "teacher", "System Administrator", "admin.security@edumetrics-school.edu", None, now_str),
            ("STU1001", hash_password("student123"), "student", "Aarav Smith", "aarav.smith@student-school.edu", "STU1001", now_str),
            ("STU1002", hash_password("student123"), "student", "Emma Johnson", "emma.johnson@student-school.edu", "STU1002", now_str),
            ("STU1003", hash_password("student123"), "student", "Liam Williams", "liam.williams@student-school.edu", "STU1003", now_str)
        ]
        cursor.executemany("""
        INSERT INTO users (username, password_hash, role, name, email, student_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, seed_users)
        
        cursor.execute("INSERT OR IGNORE INTO system_config (key, value) VALUES ('production_mode', 'false')")
        cursor.execute("INSERT OR IGNORE INTO system_config (key, value) VALUES ('smtp_enabled', 'false')")
        cursor.execute("INSERT OR IGNORE INTO system_config (key, value) VALUES ('smtp_server', 'smtp.gmail.com')")
        cursor.execute("INSERT OR IGNORE INTO system_config (key, value) VALUES ('smtp_port', '587')")
        cursor.execute("INSERT OR IGNORE INTO system_config (key, value) VALUES ('smtp_user', '')")
        cursor.execute("INSERT OR IGNORE INTO system_config (key, value) VALUES ('smtp_password', '')")
        cursor.execute("INSERT OR IGNORE INTO system_config (key, value) VALUES ('sender_name', 'EduMetrics Security Shield')")
        conn.commit()
    conn.close()

def get_config_val(key: str, default: str = "") -> str:
    """Retrieve system configuration value."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM system_config WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row['value'] if row else default

def set_config_val(key: str, value: str) -> None:
    """Set system configuration value."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO system_config (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

def get_user_by_username(username: str) -> Optional[Dict]:
    """Retrieve user record by username, student ID, or email."""
    conn = get_db_connection()
    cursor = conn.cursor()
    clean_u = username.strip().lower()
    cursor.execute("""
    SELECT * FROM users WHERE LOWER(username) = ? OR LOWER(student_id) = ? OR LOWER(email) = ?
    """, (clean_u, clean_u, clean_u))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_all_users() -> List[Dict]:
    """Retrieve list of all registered users."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, role, name, email, student_id, created_at, last_login FROM users ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_user_password(username: str, new_password: str) -> tuple[bool, str]:
    """Update private password for an existing account."""
    if len(new_password) < 4:
        return False, "Password must be at least 4 characters long."
        
    conn = get_db_connection()
    cursor = conn.cursor()
    new_hash = hash_password(new_password)
    cursor.execute("UPDATE users SET password_hash = ? WHERE LOWER(username) = ? OR LOWER(email) = ?", (new_hash, username.strip().lower(), username.strip().lower()))
    updated = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    if updated:
        return True, "Password updated successfully!"
    return False, "Account not found."

def update_user_profile(username: str, new_name: str, new_email: str) -> tuple[bool, str]:
    """Update user personal profile details (name, email for alerts)."""
    if len(new_name.strip()) < 2:
        return False, "Please enter a valid full name."
    if "@" not in new_email:
        return False, "Please enter a valid email address."
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE users SET name = ?, email = ? WHERE LOWER(username) = ?
    """, (new_name.strip(), new_email.strip(), username.strip().lower()))
    updated = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    if updated:
        return True, "Profile details updated successfully!"
    return False, "Account not found."

def store_password_reset_token(username: str, email: str, token: str, expires_minutes: int = 15) -> None:
    """Store a generated OTP token in database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    expires_at = (datetime.now() + timedelta(minutes=expires_minutes)).strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT INTO password_resets (username, email, reset_token, expires_at, used)
    VALUES (?, ?, ?, ?, 0)
    """, (username, email, token, expires_at))
    conn.commit()
    conn.close()

def verify_reset_token(username: str, token: str) -> Tuple[bool, str]:
    """Check if token is valid and not expired."""
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    clean_u = username.strip().lower()
    clean_token = token.strip()
    
    cursor.execute("""
    SELECT * FROM password_resets 
    WHERE (LOWER(username) = ? OR LOWER(email) = ?) 
      AND reset_token = ? 
      AND used = 0 
      AND expires_at >= ?
    ORDER BY id DESC LIMIT 1
    """, (clean_u, clean_u, clean_token, now_str))
    
    row = cursor.fetchone()
    if row:
        # Mark as used
        cursor.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (row['id'],))
        conn.commit()
        conn.close()
        return True, "Token verified successfully."
        
    conn.close()
    return False, "Invalid or expired reset code. Please request a new one."

# Initialize DB schema
init_database()

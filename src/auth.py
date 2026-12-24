"""
Authentication and User Management Module for Student Performance Analyzer.
Uses SQLite for user storage, session tracking, password resets, and security alert integration.
"""

from datetime import datetime
from typing import Optional, Dict, Tuple, List
from src.db import (
    get_user_by_username,
    get_all_users,
    hash_password,
    verify_password,
    is_legacy_hash,
    update_user_password,
    update_user_profile,
    verify_reset_token,
    get_db_connection
)
from src.security import record_and_dispatch_security_alert, dispatch_password_reset_code

def authenticate_user(username: str, password: str) -> Tuple[Optional[Dict], str, Optional[Dict]]:
    """
    Verify user credentials against SQLite database.
    Returns: (user_data or None, status_string, security_alert_event or None)
    """
    clean_u = username.strip()
    if not clean_u or not password:
        return None, "INVALID_INPUT", None
        
    user = get_user_by_username(clean_u)
    if not user:
        return None, "USER_NOT_FOUND", None
        
    # Verify hash
    if verify_password(password, user['password_hash']):
        if is_legacy_hash(user['password_hash']):
            # Upgrade old hashes the first time the user signs in
            update_user_password(user['username'], password)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET last_login = ? WHERE id = ?", (now_str, user['id']))
            conn.commit()
            conn.close()
        except Exception:
            pass
            
        user_dict = dict(user)
        user_dict.pop('password_hash', None)
        return user_dict, "SUCCESS", None
    else:
        alert_event = record_and_dispatch_security_alert(user)
        return None, "WRONG_PASSWORD_ALERT_TRIGGERED", alert_event

def register_user(username: str, password: str, role: str, name: str, email: Optional[str] = None, student_id: Optional[str] = None) -> tuple[bool, str]:
    """Register a new user in the SQLite database."""
    clean_username = username.strip()
    clean_name = name.strip()
    
    if not clean_username or len(clean_username) < 3:
        return False, "Username / ID must be at least 3 characters long."
    if not password or len(password) < 4:
        return False, "Password must be at least 4 characters long."
    if not clean_name or len(clean_name) < 2:
        return False, "Please enter a valid full name."
        
    existing = get_user_by_username(clean_username)
    if existing:
        return False, f"Username or Email '{clean_username}' is already registered. Please choose another."
        
    clean_email = email.strip() if email and "@" in email else f"{clean_username.lower()}@student-school.edu"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    pwd_hash = hash_password(password)
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO users (username, password_hash, role, name, email, student_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (clean_username, pwd_hash, role, clean_name, clean_email, student_id.strip() if student_id else None, now_str))
        conn.commit()
        conn.close()
        return True, f"Account successfully created for {clean_name} ({role.title()})!"
    except Exception as e:
        return False, f"Database error: {e}"

def request_password_reset(username_or_email: str) -> Tuple[bool, str, Optional[Dict]]:
    """Initiate password reset: find user and dispatch 6-digit verification code."""
    clean_val = username_or_email.strip()
    if not clean_val:
        return False, "Please enter your username, student ID, or registered email.", None
        
    user = get_user_by_username(clean_val)
    if not user:
        return False, f"No account found matching '{clean_val}'. Please check your input.", None
        
    ok, msg, code, html_preview = dispatch_password_reset_code(user)
    info = {
        "username": user['username'],
        "email": user['email'],
        "name": user['name'],
        "code": code,
        "delivery_message": msg,
        "html_preview": html_preview
    }
    return True, f"Verification code dispatched to {user['email']}", info

def reset_password_with_token(username_or_email: str, token: str, new_password: str) -> Tuple[bool, str]:
    """Verify 6-digit OTP token and update password."""
    clean_val = username_or_email.strip()
    clean_tok = token.strip()
    
    if not clean_tok or len(clean_tok) != 6:
        return False, "Please enter a valid 6-digit verification code."
    if not new_password or len(new_password) < 4:
        return False, "New password must be at least 4 characters long."
        
    verified, v_msg = verify_reset_token(clean_val, clean_tok)
    if not verified:
        return False, v_msg
        
    return update_user_password(clean_val, new_password)

def list_all_students() -> List[Dict]:
    """List all registered student users."""
    users = get_all_users()
    return [u for u in users if u.get('role') == 'student']

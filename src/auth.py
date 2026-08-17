"""
Authentication and User Management Module for Student Performance Analyzer.
Provides Role-Based Access Control (Teacher vs Student), password hashing,
session persistence, and integration with the Security Email Alert Engine.
"""

import json
import os
import hashlib
from typing import Optional, Dict, Tuple
from src.security import record_and_dispatch_security_alert

AUTH_DB_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "users.json")

def hash_password(password: str) -> str:
    """Hash password using SHA-256 with salt."""
    salt = "edumetrics_salt_2026"
    return hashlib.sha256((password + salt).encode('utf-8')).hexdigest()

def get_default_users() -> dict:
    """Default seed users with configured emails for security alerts."""
    return {
        "teacher": {
            "username": "teacher",
            "password_hash": hash_password("admin123"),
            "role": "teacher",
            "name": "Prof. Anderson",
            "email": "anderson.faculty@edumetrics-school.edu",
            "student_id": None
        },
        "admin": {
            "username": "admin",
            "password_hash": hash_password("admin123"),
            "role": "teacher",
            "name": "System Administrator",
            "email": "admin.security@edumetrics-school.edu",
            "student_id": None
        },
        "STU1001": {
            "username": "STU1001",
            "password_hash": hash_password("student123"),
            "role": "student",
            "name": "Aarav Smith",
            "email": "aarav.smith@student-school.edu",
            "student_id": "STU1001"
        },
        "STU1002": {
            "username": "STU1002",
            "password_hash": hash_password("student123"),
            "role": "student",
            "name": "Emma Johnson",
            "email": "emma.johnson@student-school.edu",
            "student_id": "STU1002"
        },
        "STU1003": {
            "username": "STU1003",
            "password_hash": hash_password("student123"),
            "role": "student",
            "name": "Liam Williams",
            "email": "liam.williams@student-school.edu",
            "student_id": "STU1003"
        }
    }

def load_users() -> dict:
    """Load user accounts from local JSON file or create with default credentials."""
    os.makedirs(os.path.dirname(AUTH_DB_FILE), exist_ok=True)
    if not os.path.exists(AUTH_DB_FILE):
        default_users = get_default_users()
        save_users(default_users)
        return default_users
    
    try:
        with open(AUTH_DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Ensure email field exists on all loaded users
            for u_k, u_v in data.items():
                if 'email' not in u_v:
                    u_v['email'] = f"{u_v.get('username', 'user').lower()}@edumetrics-school.edu"
            return data
    except Exception:
        default_users = get_default_users()
        save_users(default_users)
        return default_users

def save_users(users: dict) -> None:
    """Save user accounts to local JSON file."""
    os.makedirs(os.path.dirname(AUTH_DB_FILE), exist_ok=True)
    with open(AUTH_DB_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=4)

def authenticate_user(username: str, password: str) -> Tuple[Optional[Dict], str, Optional[Dict]]:
    """
    Verify user credentials.
    Returns: (user_data or None, status_string, security_alert_event or None)
    """
    users = load_users()
    clean_username = username.strip()
    
    # Locate user by username or ID
    matched_user = None
    for u_key, u_data in users.items():
        if u_key.lower() == clean_username.lower() or u_data.get('username', '').lower() == clean_username.lower():
            matched_user = u_data
            break
            
    if not matched_user:
        return None, "USER_NOT_FOUND", None
        
    # Check password
    if matched_user['password_hash'] == hash_password(password):
        return matched_user, "SUCCESS", None
    else:
        # UNAUTHORIZED ATTEMPT: Trigger security alert & dispatch email notification!
        alert_event = record_and_dispatch_security_alert(matched_user)
        return None, "WRONG_PASSWORD_ALERT_TRIGGERED", alert_event

def register_user(username: str, password: str, role: str, name: str, email: Optional[str] = None, student_id: Optional[str] = None) -> tuple[bool, str]:
    """Register a new user with email notification support."""
    users = load_users()
    clean_username = username.strip()
    
    if not clean_username or len(clean_username) < 3:
        return False, "Username must be at least 3 characters long."
    if not password or len(password) < 4:
        return False, "Password must be at least 4 characters long."
    if not name or len(name.strip()) < 2:
        return False, "Please enter a valid full name."
        
    for u_key, u_data in users.items():
        if u_key.lower() == clean_username.lower():
            return False, f"Username '{clean_username}' is already taken. Please choose another."
            
    clean_email = email.strip() if email and "@" in email else f"{clean_username.lower()}@student-school.edu"
    
    users[clean_username] = {
        "username": clean_username,
        "password_hash": hash_password(password),
        "role": role,
        "name": name.strip(),
        "email": clean_email,
        "student_id": student_id.strip() if student_id else None
    }
    save_users(users)
    return True, f"Account successfully created for {name} ({role.title()})!"

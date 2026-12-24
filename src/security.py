"""
Security, Password Reset, and Real-World Email Notification Engine for Student Performance Analyzer.
Uses SQLite for tamper-resistant audit logs and supports production SMTP delivery (Gmail, Outlook, Custom).
"""

import os
import smtplib
import secrets
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Optional, List, Dict, Tuple
from src.db import get_db_connection, get_config_val, set_config_val, store_password_reset_token

def load_email_config() -> dict:
    """Load SMTP email configuration from SQLite database, environment variables, or Streamlit secrets."""
    # Check SQLite first
    db_enabled = get_config_val("smtp_enabled", "false").lower() == "true"
    db_user = get_config_val("smtp_user", "")
    db_pass = get_config_val("smtp_password", "")
    db_server = get_config_val("smtp_server", "smtp.gmail.com")
    db_port = int(get_config_val("smtp_port", "587"))
    db_sender = get_config_val("sender_name", "EduMetrics Security Shield")
    
    # Check Environment Variables / Cloud Secrets as fallback
    env_user = os.getenv("SMTP_USER", "")
    env_pass = os.getenv("SMTP_PASSWORD", "")
    env_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    env_port = int(os.getenv("SMTP_PORT", "587"))
    
    final_user = db_user if db_user else env_user
    final_pass = db_pass if db_pass else env_pass
    final_server = db_server if db_server else env_server
    final_port = db_port if db_port else env_port
    final_enabled = db_enabled or bool(final_user and final_pass)
    
    return {
        "enabled": final_enabled,
        "smtp_server": final_server,
        "smtp_port": final_port,
        "smtp_user": final_user,
        "smtp_password": final_pass,
        "sender_name": db_sender
    }

def save_email_config(config: dict) -> None:
    """Save SMTP email configuration to SQLite database."""
    set_config_val("smtp_enabled", str(config.get("enabled", False)).lower())
    set_config_val("smtp_server", str(config.get("smtp_server", "smtp.gmail.com")))
    set_config_val("smtp_port", str(config.get("smtp_port", 587)))
    set_config_val("smtp_user", str(config.get("smtp_user", "")).strip())
    set_config_val("smtp_password", str(config.get("smtp_password", "")).strip())
    set_config_val("sender_name", str(config.get("sender_name", "EduMetrics Security Shield")).strip())

def load_security_logs() -> List[Dict]:
    """Load logged security events from SQLite."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT event_id as id, timestamp, username, name, email, role, ip_address, event_type, status, details as delivery_message, html_preview
    FROM security_logs
    ORDER BY id DESC
    LIMIT 100
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def format_security_email_html(account_name: str, username: str, target_email: str, timestamp_str: str, ip_address: str = "127.0.0.1") -> str:
    """Create a clean, modern HTML security notification email body."""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #F8FAFC; margin: 0; padding: 20px; color: #1E293B; }}
            .email-card {{ max-width: 540px; margin: 0 auto; background: #FFFFFF; border-radius: 12px; border: 1px solid #E2E8F0; overflow: hidden; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }}
            .header {{ background: #DC2626; color: white; padding: 20px 24px; }}
            .header h2 {{ margin: 0; font-size: 20px; }}
            .content {{ padding: 24px; }}
            .alert-box {{ background: #FEF2F2; border-left: 4px solid #DC2626; padding: 14px 16px; border-radius: 6px; margin: 16px 0; }}
            .detail-table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
            .detail-table td {{ padding: 8px 0; border-bottom: 1px solid #F1F5F9; font-size: 14px; }}
            .detail-label {{ color: #64748B; font-weight: 600; width: 40%; }}
            .detail-value {{ color: #0F172A; font-weight: 700; }}
            .footer {{ background: #F8FAFC; padding: 16px 24px; font-size: 12px; color: #64748B; text-align: center; border-top: 1px solid #E2E8F0; }}
        </style>
    </head>
    <body>
        <div class="email-card">
            <div class="header">
                <h2>🚨 Security Alert: Unauthorized Access Attempt</h2>
            </div>
            <div class="content">
                <p>Hello <b>{account_name}</b>,</p>
                <div class="alert-box">
                    <strong>Warning:</strong> Someone recently attempted to sign in to your EduMetrics student/faculty account with an incorrect password.
                </div>
                <table class="detail-table">
                    <tr>
                        <td class="detail-label">Account Username / ID:</td>
                        <td class="detail-value">{username}</td>
                    </tr>
                    <tr>
                        <td class="detail-label">Target Email:</td>
                        <td class="detail-value">{target_email}</td>
                    </tr>
                    <tr>
                        <td class="detail-label">Time of Attempt:</td>
                        <td class="detail-value">{timestamp_str}</td>
                    </tr>
                    <tr>
                        <td class="detail-label">Origin IP Address:</td>
                        <td class="detail-value">{ip_address} (Local / Network)</td>
                    </tr>
                    <tr>
                        <td class="detail-label">Status:</td>
                        <td class="detail-value" style="color: #DC2626;">BLOCKED & LOGGED</td>
                    </tr>
                </table>
                <p style="margin-top: 20px; font-size: 14px; color: #334155;">
                    If this was <b>you</b> having trouble remembering your password, you can use the 'Forgot Password' link on the login page.<br><br>
                    If this was <b>not you</b>, someone may be attempting to access your private academic data. Please inform your faculty administrator or update your password immediately.
                </p>
            </div>
            <div class="footer">
                EduMetrics Academic Data Security System &bull; Automated Dispatch
            </div>
        </div>
    </body>
    </html>
    """

def format_password_reset_email_html(account_name: str, username: str, reset_code: str, expires_minutes: int = 15) -> str:
    """Create HTML password reset verification email."""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #F8FAFC; margin: 0; padding: 20px; color: #1E293B; }}
            .email-card {{ max-width: 540px; margin: 0 auto; background: #FFFFFF; border-radius: 12px; border: 1px solid #E2E8F0; overflow: hidden; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }}
            .header {{ background: #2563EB; color: white; padding: 20px 24px; }}
            .header h2 {{ margin: 0; font-size: 20px; }}
            .content {{ padding: 24px; }}
            .otp-box {{ background: #EFF6FF; border: 2px dashed #3B82F6; border-radius: 8px; padding: 18px; text-align: center; margin: 20px 0; }}
            .otp-code {{ font-size: 32px; font-weight: 800; letter-spacing: 6px; color: #1E40AF; font-family: monospace; }}
            .footer {{ background: #F8FAFC; padding: 16px 24px; font-size: 12px; color: #64748B; text-align: center; border-top: 1px solid #E2E8F0; }}
        </style>
    </head>
    <body>
        <div class="email-card">
            <div class="header">
                <h2>🔐 EduMetrics Password Reset Request</h2>
            </div>
            <div class="content">
                <p>Hello <b>{account_name}</b> (<code>{username}</code>),</p>
                <p>We received a request to reset your EduMetrics account password. Use the 6-digit verification code below:</p>
                <div class="otp-box">
                    <div style="font-size: 13px; color: #60A5FA; text-transform: uppercase; font-weight: 700; margin-bottom: 6px;">Your 6-Digit Reset Code</div>
                    <div class="otp-code">{reset_code}</div>
                    <div style="font-size: 12px; color: #64748B; margin-top: 6px;">Valid for {expires_minutes} minutes</div>
                </div>
                <p style="font-size: 14px; color: #475569;">
                    Enter this code on the password reset screen to set your new password.<br><br>
                    <i>If you did not request this password reset, please disregard this email. Your account remains secure.</i>
                </p>
            </div>
            <div class="footer">
                EduMetrics Academic Data Security System &bull; Automated Dispatch
            </div>
        </div>
    </body>
    </html>
    """

def send_real_email(to_email: str, subject: str, html_body: str, config: dict) -> tuple[bool, str]:
    """Send an actual email using SMTP credentials with friendly error diagnostics."""
    smtp_user = config.get("smtp_user", "").strip()
    smtp_pass = config.get("smtp_password", "").strip()
    
    if not smtp_user or not smtp_pass:
        return False, "SMTP username or password missing. Please configure your email in Admin Settings."
        
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        sender_name = config.get("sender_name", "EduMetrics Security")
        msg["From"] = f"{sender_name} <{smtp_user}>"
        msg["To"] = to_email.strip()
        msg.attach(MIMEText(html_body, "html"))
        
        server_addr = config.get("smtp_server", "smtp.gmail.com").strip()
        port = int(config.get("smtp_port", 587))
        
        if port == 465:
            with smtplib.SMTP_SSL(server_addr, port, timeout=12) as server:
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_user, [to_email.strip()], msg.as_string())
        else:
            with smtplib.SMTP(server_addr, port, timeout=12) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_user, [to_email.strip()], msg.as_string())
                
        return True, f"Real email successfully delivered to {to_email} via {server_addr}!"
    except smtplib.SMTPAuthenticationError as e:
        if "gmail" in config.get("smtp_server", "").lower():
            return False, "Gmail authentication rejected. For Gmail, Google requires a 16-character App Password (go to myaccount.google.com/apppasswords) instead of your regular password."
        return False, f"SMTP Authentication Error: {e}"
    except Exception as e:
        return False, f"SMTP delivery error: {e}"

def record_and_dispatch_security_alert(user_data: dict, ip_address: str = "127.0.0.1") -> dict:
    """Log an unauthorized login attempt and dispatch a real or simulated email alert."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    username = user_data.get('username', 'Unknown')
    name = user_data.get('name', username)
    email = user_data.get('email', f"{username.lower()}@edumetrics-school.edu")
    role = user_data.get('role', 'student')
    
    html_content = format_security_email_html(
        account_name=name,
        username=username,
        target_email=email,
        timestamp_str=now_str,
        ip_address=ip_address
    )
    
    config = load_email_config()
    delivery_status = "SIMULATED_LOCAL_DISPATCH"
    delivery_message = "Logged in security audit database (SMTP disabled)"
    
    if config.get("enabled", False) and config.get("smtp_user") and config.get("smtp_password"):
        success, msg = send_real_email(
            to_email=email,
            subject=f"🚨 Security Alert: Unauthorized Access Attempt on Account {username}",
            html_body=html_content,
            config=config
        )
        delivery_status = "REAL_EMAIL_DELIVERED" if success else "SMTP_DELIVERY_FAILED"
        delivery_message = msg
        
    event_id = f"SEC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{username}"
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO security_logs (event_id, timestamp, username, name, email, role, ip_address, event_type, status, details, html_preview)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (event_id, now_str, username, name, email, role, ip_address, "FAILED_LOGIN_ATTEMPT", delivery_status, delivery_message, html_content))
        conn.commit()
        conn.close()
    except Exception:
        pass
        
    return {
        "id": event_id,
        "timestamp": now_str,
        "username": username,
        "name": name,
        "email": email,
        "role": role,
        "ip_address": ip_address,
        "event_type": "FAILED_LOGIN_ATTEMPT",
        "status": delivery_status,
        "delivery_message": delivery_message,
        "html_preview": html_content
    }

def dispatch_password_reset_code(user_data: dict) -> Tuple[bool, str, str, str]:
    """Generate 6-digit OTP code, store in DB, and dispatch real or simulated email."""
    username = user_data.get('username')
    email = user_data.get('email')
    name = user_data.get('name', username)
    
    # Generate secure 6-digit random code
    reset_code = f"{secrets.randbelow(900000) + 100000}"
    store_password_reset_token(username, email, reset_code, expires_minutes=15)
    
    html_content = format_password_reset_email_html(name, username, reset_code, expires_minutes=15)
    config = load_email_config()
    
    delivery_status_msg = ""
    is_real_delivered = False
    
    if config.get("enabled", False) and config.get("smtp_user") and config.get("smtp_password"):
        ok, msg = send_real_email(
            to_email=email,
            subject=f"🔐 Password Reset Code for EduMetrics: {reset_code}",
            html_body=html_content,
            config=config
        )
        is_real_delivered = ok
        delivery_status_msg = msg
    else:
        delivery_status_msg = f"Reset code {reset_code} generated for {email} (SMTP offline/simulation mode)."
        
    return True, delivery_status_msg, reset_code, html_content

"""
Security and Real-World Email Notification Engine for Student Performance Analyzer.
Supports real email delivery via Gmail, Outlook, Yahoo, and Custom SMTP servers
with fallback to local audit logs.
"""

import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Optional, List, Dict

SECURITY_LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "security_alerts.json")
EMAIL_CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "email_config.json")

def load_email_config() -> dict:
    """Load SMTP email configuration from JSON file or environment variables."""
    default_config = {
        "enabled": False,
        "smtp_server": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
        "smtp_port": int(os.getenv("SMTP_PORT", "587")),
        "smtp_user": os.getenv("SMTP_USER", ""),
        "smtp_password": os.getenv("SMTP_PASSWORD", ""),
        "sender_name": "EduMetrics Security Shield"
    }
    
    if os.path.exists(EMAIL_CONFIG_FILE):
        try:
            with open(EMAIL_CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                default_config.update(saved)
        except Exception:
            pass
            
    return default_config

def save_email_config(config: dict) -> None:
    """Save SMTP email configuration to JSON file."""
    os.makedirs(os.path.dirname(EMAIL_CONFIG_FILE), exist_ok=True)
    with open(EMAIL_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)

def load_security_logs() -> List[Dict]:
    """Load logged security events."""
    if not os.path.exists(SECURITY_LOG_FILE):
        return []
    try:
        with open(SECURITY_LOG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_security_logs(logs: List[Dict]) -> None:
    """Save security events to JSON."""
    os.makedirs(os.path.dirname(SECURITY_LOG_FILE), exist_ok=True)
    with open(SECURITY_LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=4)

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
                    If this was <b>you</b> having trouble remembering your password, no action is required.<br><br>
                    If this was <b>not you</b>, someone may be attempting to access your private academic data. Please inform your faculty administrator or update your password.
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
    """Send an actual email using SMTP credentials."""
    if not config.get("smtp_user") or not config.get("smtp_password"):
        return False, "SMTP username or password missing."
        
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        sender_name = config.get("sender_name", "EduMetrics Security")
        msg["From"] = f"{sender_name} <{config['smtp_user']}>"
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))
        
        server_addr = config.get("smtp_server", "smtp.gmail.com")
        port = int(config.get("smtp_port", 587))
        
        if port == 465:
            # SSL
            with smtplib.SMTP_SSL(server_addr, port, timeout=10) as server:
                server.login(config["smtp_user"], config["smtp_password"])
                server.sendmail(config["smtp_user"], [to_email], msg.as_string())
        else:
            # STARTTLS (Port 587)
            with smtplib.SMTP(server_addr, port, timeout=10) as server:
                server.starttls()
                server.login(config["smtp_user"], config["smtp_password"])
                server.sendmail(config["smtp_user"], [to_email], msg.as_string())
                
        return True, f"Real email delivered successfully to {to_email}!"
    except Exception as e:
        return False, f"SMTP delivery error: {e}"

def record_and_dispatch_security_alert(user_data: dict, ip_address: str = "127.0.0.1") -> dict:
    """Log an unauthorized login attempt and dispatch a real or simulated email alert."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    username = user_data.get('username', 'Unknown')
    name = user_data.get('name', username)
    email = user_data.get('email', f"{username.lower()}@edumetrics-school.edu")
    
    html_content = format_security_email_html(
        account_name=name,
        username=username,
        target_email=email,
        timestamp_str=now_str,
        ip_address=ip_address
    )
    
    config = load_email_config()
    delivery_status = "SIMULATED_LOCAL_DISPATCH"
    delivery_message = "Dispatched to local security shield"
    
    # If real SMTP is configured and enabled, send the real email!
    if config.get("enabled", False) and config.get("smtp_user"):
        success, msg = send_real_email(
            to_email=email,
            subject=f"🚨 Security Alert: Unauthorized Access Attempt on Account {username}",
            html_body=html_content,
            config=config
        )
        delivery_status = "REAL_EMAIL_DELIVERED" if success else "SMTP_DELIVERY_FAILED"
        delivery_message = msg
        
    event = {
        "id": f"SEC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{username}",
        "timestamp": now_str,
        "username": username,
        "name": name,
        "email": email,
        "role": user_data.get('role', 'student'),
        "ip_address": ip_address,
        "event_type": "FAILED_LOGIN_ATTEMPT",
        "status": delivery_status,
        "delivery_message": delivery_message,
        "html_preview": html_content
    }
    
    # Save to local audit logs
    logs = load_security_logs()
    logs.insert(0, event)
    save_security_logs(logs[:100])
    
    return event

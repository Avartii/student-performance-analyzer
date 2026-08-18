"""
Emergency Admin Password Reset Tool for EduMetrics Portal.
Allows resetting passwords for any account (teacher, admin, or students) from the command line.
"""

import sys
import os

# Ensure local src module is discoverable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.db import update_user_password, get_user_by_username, get_all_users

def main():
    print("=" * 60)
    print("   EduMetrics Emergency Password Reset Tool")
    print("=" * 60)
    
    if len(sys.argv) >= 3:
        username = sys.argv[1].strip()
        new_password = sys.argv[2].strip()
    else:
        print("\nRegistered Accounts in Database:")
        for u in get_all_users():
            print(f" • ID: {u['username']:<12} | Role: {u['role']:<8} | Name: {u['name']}")
            
        print("\n------------------------------------------------------------")
        username = input("Enter Username to Reset (default: teacher): ").strip() or "teacher"
        new_password = input("Enter New Password (default: admin123): ").strip() or "admin123"
        
    ok, msg = update_user_password(username, new_password)
    if ok:
        print(f"\n✅ SUCCESS: Password for '{username}' has been updated to '{new_password}'.")
        print("You can now log in at: http://localhost:8501")
    else:
        print(f"\n❌ ERROR: {msg}")

if __name__ == "__main__":
    main()

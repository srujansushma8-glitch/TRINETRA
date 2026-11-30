#!/usr/bin/env python3
"""
TRINETRA CLI Tool - Provision Authorized Administrator

Usage:
    python scripts/create_admin.py --username admin --email admin@agency.gov --password "StrongPass123!" --badge "KAR-POL-0001"
Or run interactively (prompts securely for password without echo).
"""

import os
import sys
import getpass
import argparse
from pathlib import Path

# Add backend directory to sys.path
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, engine, Base
from app.models import User
from app.auth.security import get_password_hash, validate_password_strength

def main():
    parser = argparse.ArgumentParser(description="TRINETRA - Provision Initial Administrator Account")
    parser.add_argument("--username", help="Administrator username")
    parser.add_argument("--email", help="Administrator email address")
    parser.add_argument("--password", help="Strong password (min 10 chars, uppercase, lowercase, number, symbol)")
    parser.add_argument("--fullname", default="System Administrator", help="Full name of investigator")
    parser.add_argument("--badge", default="SYS-ADMIN-01", help="Officer badge number")
    args = parser.parse_args()

    # Interactive prompts if arguments omitted
    username = args.username or input("Enter administrator username: ").strip()
    if not username:
        print("[ERROR] Username cannot be blank.")
        sys.exit(1)

    email = args.email or input("Enter administrator email: ").strip()
    if not email:
        print("[ERROR] Email cannot be blank.")
        sys.exit(1)

    password = args.password
    if not password:
        password = getpass.getpass("Enter secure password: ")
        confirm_pass = getpass.getpass("Confirm secure password: ")
        if password != confirm_pass:
            print("[ERROR] Passwords do not match.")
            sys.exit(1)

    # Validate NIST password complexity
    try:
        validate_password_strength(password)
    except Exception as e:
        print(f"[ERROR] Password does not meet security standards: {e}")
        sys.exit(1)

    # Ensure database schema initialized
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            print(f"[WARNING] User '{username}' already exists. Updating credentials to Administrator role...")
            existing.email = email
            existing.hashed_password = get_password_hash(password)
            existing.role = "Administrator"
            existing.full_name = args.fullname
            existing.badge_number = args.badge
            db.commit()
            print(f"[SUCCESS] User '{username}' successfully updated to Administrator.")
        else:
            new_admin = User(
                username=username,
                email=email,
                hashed_password=get_password_hash(password),
                full_name=args.fullname,
                badge_number=args.badge,
                role="Administrator"
            )
            db.add(new_admin)
            db.commit()
            print(f"[SUCCESS] Authorized Administrator '{username}' provisioned successfully.")
    finally:
        db.close()

if __name__ == "__main__":
    main()

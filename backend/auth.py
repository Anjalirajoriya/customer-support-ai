"""
auth.py — Simple opaque-token authentication (no JWT).

Flow:
1. POST /register with email + password -> account created, password hashed with bcrypt
2. POST /login with email + password -> returns a random opaque token, stored in auth_tokens table
3. Every subsequent request includes: Authorization: Bearer <token>
4. get_current_user() looks up the token in the DB and returns the user, or raises 401

This is intentionally simple (no expiry, no refresh tokens) — enough to demonstrate
real auth for a student project without JWT complexity. Add expiry later if you want
to extend it.
"""

import secrets
from datetime import datetime, timezone
from fastapi import Header, HTTPException
from passlib.context import CryptContext

from database import get_connection

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def register_user(email: str, password: str):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")

    password_hash = hash_password(password)
    cursor.execute(
        "INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
        (email, password_hash, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return {"id": user_id, "email": email}


def login_user(email: str, password: str):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, password_hash FROM users WHERE email = ?", (email,))
    row = cursor.fetchone()

    if not row or not verify_password(password, row["password_hash"]):
        conn.close()
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = secrets.token_hex(32)
    cursor.execute(
        "INSERT INTO auth_tokens (token, user_id, created_at) VALUES (?, ?, ?)",
        (token, row["id"], datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    conn.close()

    return {"token": token, "user_id": row["id"]}


def get_current_user(authorization: str = Header(None)):
    """FastAPI dependency — use as: def route(user = Depends(get_current_user))"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

    token = authorization.replace("Bearer ", "").strip()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT users.id, users.email FROM auth_tokens
           JOIN users ON users.id = auth_tokens.user_id
           WHERE auth_tokens.token = ?""",
        (token,),
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return {"id": row["id"], "email": row["email"]}
from datetime import datetime, timezone
from fastapi import Cookie, Depends, HTTPException
from db import get_connection
from security import hash_token
from config import (
    ENFORCE_DOMAIN_WHITELIST,
    ALLOWED_DOMAINS,
    SESSION_IDLE_TIMEOUT,
    SESSION_ABSOLUTE_TIMEOUT,
)

###############################################################################
### Dependencies & helper functions                                         ###
###############################################################################

def check_domain(email: str) -> None:
    if not ENFORCE_DOMAIN_WHITELIST:
        return
    domain = email.split("@", 1)[1]
    if domain not in ALLOWED_DOMAINS:
        raise HTTPException(status_code=400, detail="Email domain not authorized")


def get_current_user(session_id: str | None = Cookie(default=None)) -> dict:
    if session_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    session_hash = hash_token(session_id)
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT s.id AS row_id, s.created_at, s.expires_at,
                       u.id AS user_id, u.first_name, u.last_name, u.email, u.role
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.session_token_hash = %s AND u.is_active = TRUE AND u.is_banned = FALSE
                """,
                (session_hash,),
            )
            session = cursor.fetchone()
            if session is None:
                raise HTTPException(status_code=401, detail="Not authenticated")

            absolute_limit = session["created_at"] + SESSION_ABSOLUTE_TIMEOUT
            if session["expires_at"] < now_utc or absolute_limit < now_utc:
                cursor.execute("DELETE FROM sessions WHERE id = %s", (session["row_id"],))
                conn.commit()
                raise HTTPException(status_code=401, detail="Session expired")

            # Sliding expiration: +30 min, never beyond the 24h absolute limit
            new_expiry = min(now_utc + SESSION_IDLE_TIMEOUT, absolute_limit)
            cursor.execute(
                "UPDATE sessions SET expires_at = %s WHERE id = %s",
                (new_expiry, session["row_id"]),
            )
        conn.commit()
    finally:
        conn.close()

    return {
        "id": session["user_id"],
        "first_name": session["first_name"],
        "last_name": session["last_name"],
        "email": session["email"],
        "role": session["role"],
    }


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    # Role-based access control: only admins pass this check
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return user

def get_optional_user(session_id: str | None = Cookie(default=None)) -> dict | None:
    # For public routes: returns the user if logged in, None otherwise (never raises 401)
    if session_id is None:
        return None
    try:
        return get_current_user(session_id)
    except HTTPException:
        return None
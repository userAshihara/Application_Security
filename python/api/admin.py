from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from db import get_connection
from dependencies import require_admin
from schemas import BanRequest

router = APIRouter()


@router.get("/api/admin/users")
def list_users(admin: dict = Depends(require_admin)):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, first_name, last_name, email, role,
                       is_active, is_banned, created_at, last_login
                FROM users
                ORDER BY created_at DESC
                """
            )
            return cursor.fetchall()
    finally:
        conn.close()


@router.patch("/api/admin/users/{user_id}/ban")
def set_ban(user_id: int, data: BanRequest, admin: dict = Depends(require_admin)):
    if user_id == admin["id"]:
        raise HTTPException(status_code=400, detail="You cannot ban yourself")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM users WHERE id = %s", (user_id,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="User not found")

            cursor.execute("UPDATE users SET is_banned = %s WHERE id = %s", (data.is_banned, user_id))
            if data.is_banned:
                # A banned user is logged out everywhere right away
                cursor.execute("DELETE FROM sessions WHERE user_id = %s", (user_id,))
        conn.commit()
    finally:
        conn.close()

    return {"message": "User banned" if data.is_banned else "User unbanned"}
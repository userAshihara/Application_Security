from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from db import get_connection
from dependencies import get_current_user
from schemas import RatingRequest

router = APIRouter()


@router.post("/api/memes/{meme_id}/rate")
def rate_meme(meme_id: int, data: RatingRequest, user: dict = Depends(get_current_user)):
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM memes WHERE id = %s", (meme_id,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Meme not found")

            # One rating per user and meme: a second rating replaces the first one
            cursor.execute(
                """
                INSERT INTO ratings (meme_id, user_id, score, created_at)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE score = VALUES(score), created_at = VALUES(created_at)
                """,
                (meme_id, user["id"], data.score, now_utc),
            )
        conn.commit()
    finally:
        conn.close()

    return {"message": "Rating saved", "score": data.score}

@router.delete("/api/memes/{meme_id}/rate")
def delete_rating(meme_id: int, user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            # Only the user's own rating can be removed
            cursor.execute(
                "DELETE FROM ratings WHERE meme_id = %s AND user_id = %s",
                (meme_id, user["id"]),
            )
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Rating not found")
        conn.commit()
    finally:
        conn.close()

    return {"message": "Rating deleted"}
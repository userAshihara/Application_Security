from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from db import get_connection
from dependencies import get_current_user
from schemas import CommentRequest

router = APIRouter()


@router.post("/api/memes/{meme_id}/comments", status_code=201)
def add_comment(meme_id: int, data: CommentRequest, user: dict = Depends(get_current_user)):
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM memes WHERE id = %s", (meme_id,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Meme not found")

            cursor.execute(
                "INSERT INTO comments (meme_id, user_id, content, created_at) VALUES (%s, %s, %s, %s)",
                (meme_id, user["id"], data.content, now_utc),
            )
            comment_id = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    return {"id": comment_id, "message": "Comment added"}


@router.delete("/api/comments/{comment_id}")
def delete_comment(comment_id: int, user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, user_id FROM comments WHERE id = %s", (comment_id,))
            comment = cursor.fetchone()
            if comment is None:
                raise HTTPException(status_code=404, detail="Comment not found")

            # Role-based access control: the author or an admin can delete
            if comment["user_id"] != user["id"] and user["role"] != "admin":
                raise HTTPException(status_code=403, detail="Not allowed to delete this comment")

            cursor.execute("DELETE FROM comments WHERE id = %s", (comment_id,))
        conn.commit()
    finally:
        conn.close()

    return {"message": "Comment deleted"}
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from db import get_connection
from dependencies import get_current_user
from config import MEME_TITLE_MAX_LENGTH
from services.memes import save_meme_image, delete_meme_image
from dependencies import get_current_user, get_optional_user

router = APIRouter()



@router.get("/api/memes")
def list_memes(q: str | None = Query(default=None, max_length=100),
               user: dict | None = Depends(get_optional_user),):
    # Public route: no login needed. With no q, the pattern "%%" matches every title
    pattern = f"%{q or ''}%"

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT m.id, m.title, m.image_filename, m.created_at,
                       u.id AS author_id, u.first_name, u.last_name,
                       ROUND(AVG(r.score), 1) AS avg_rating
                FROM memes m
                JOIN users u ON u.id = m.user_id
                LEFT JOIN ratings r ON r.meme_id = m.id
                WHERE m.title LIKE %s
                GROUP BY m.id, u.id, u.first_name, u.last_name
                ORDER BY m.created_at DESC
                """,
                (pattern,),
            )
            rows = cursor.fetchall()

            # All comments of the memes found, in one query
            comments_by_meme = {row["id"]: [] for row in rows}

            # The user's own rating of each meme (empty if nobody is logged in)
            my_ratings = {}
            if rows:
                placeholders = ", ".join(["%s"] * len(rows))
                if user is not None:
                    cursor.execute(
                        f"""
                        SELECT meme_id, score FROM ratings
                        WHERE user_id = %s AND meme_id IN ({placeholders})
                        """,
                        [user["id"], *comments_by_meme.keys()],
                    )
                    my_ratings = {r["meme_id"]: r["score"] for r in cursor.fetchall()}

            if rows:
                # The "%s" placeholders are built from the number of ids, never from user input
                placeholders = ", ".join(["%s"] * len(rows))
                cursor.execute(
                    f"""
                    SELECT c.id, c.meme_id, c.user_id, c.content, c.created_at,
                           u.first_name, u.last_name
                    FROM comments c
                    JOIN users u ON u.id = c.user_id
                    WHERE c.meme_id IN ({placeholders})
                    ORDER BY c.created_at ASC
                    """,
                    list(comments_by_meme.keys()),
                )
                for c in cursor.fetchall():
                    comments_by_meme[c["meme_id"]].append({
                        "id": c["id"],
                        "content": c["content"],
                        "author_id": c["user_id"],
                        "author": f"{c['first_name']} {c['last_name']}",
                        "created_at": c["created_at"],
                    })
    finally:
        conn.close()

    return [
        {
            "id": row["id"],
            "title": row["title"],
            "image_url": f"/uploads/{row['image_filename']}",
            "author_id": row["author_id"],
            "author": f"{row['first_name']} {row['last_name']}",
            "created_at": row["created_at"],
            "avg_rating": float(row["avg_rating"]) if row["avg_rating"] is not None else None,
            "my_rating": my_ratings.get(row["id"]),
            "comments": comments_by_meme[row["id"]],
        }
        for row in rows
    ]


@router.post("/api/memes", status_code=201)
async def create_meme(
    title: str = Form(min_length=1, max_length=MEME_TITLE_MAX_LENGTH),
    file: UploadFile = File(),
    user: dict = Depends(get_current_user),
):
    title = title.strip()
    if not title:
        raise HTTPException(status_code=422, detail="Title cannot be empty")

    filename, mime_type = await save_meme_image(file)
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO memes (user_id, title, image_filename, mime_type, created_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user["id"], title, filename, mime_type, now_utc),
            )
            meme_id = cursor.lastrowid
        conn.commit()
    except Exception:
        # The database insert failed: remove the file so it is not left orphaned
        conn.rollback()
        delete_meme_image(filename)
        raise
    finally:
        conn.close()

    return {"id": meme_id, "message": "Meme created", "image_url": f"/uploads/{filename}"}


@router.delete("/api/memes/{meme_id}")
def delete_meme(meme_id: int, user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, user_id, image_filename FROM memes WHERE id = %s",
                (meme_id,),
            )
            meme = cursor.fetchone()
            if meme is None:
                raise HTTPException(status_code=404, detail="Meme not found")

            # Role-based access control: the owner or an admin can delete
            if meme["user_id"] != user["id"] and user["role"] != "admin":
                raise HTTPException(status_code=403, detail="Not allowed to delete this meme")

            cursor.execute("DELETE FROM memes WHERE id = %s", (meme_id,))
        conn.commit()
    finally:
        conn.close()

    # Delete the file only after the database row is gone
    delete_meme_image(meme["image_filename"])
    return {"message": "Meme deleted"}
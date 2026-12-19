from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.auth import router as auth_router
from api.memes import router as memes_router
from api.comments import router as comments_router
from api.ratings import router as ratings_router
from api.admin import router as admin_router
from config import UPLOAD_DIR

###############################################################################
### App initialization & configuration                                      ###
###############################################################################

app = FastAPI(title="Meme Service API", description="API for managing authentication, memes, comments, and ratings", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)

app.include_router(auth_router)
app.include_router(memes_router)
app.include_router(comments_router)
app.include_router(ratings_router)
app.include_router(admin_router)

# Uploaded meme images are served as static files (they are never executed)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

###############################################################################
### Root endpoint                                                           ###
###############################################################################

@app.get("/")
async def root():
    return {
        "message": "Meme Service API",
        "endpoints": {
            "/api/register": "POST - Register a new user",
            "/api/activate": "GET  - Activate a user account with a token",
            "/api/login": "POST - Log in (sets the session cookie)",
            "/api/logout": "POST - Log out (deletes the session)",
            "/api/me": "GET  - Current user (requires the session cookie)",
            "/api/password-reset/request": "POST - Request a password reset link",
            "/api/password-reset/verify": "GET  - Check a password reset token",
            "/api/password-reset/confirm": "POST - Set a new password with a reset token",
            "/api/memes": "GET (public, ?q= search, comments and ratings) and POST (upload, login required)",
            "/api/memes/{meme_id}": "DELETE - Owner or admin",
            "/api/memes/{meme_id}/comments": "POST - Add a comment (login required)",
            "/api/comments/{comment_id}": "DELETE - Author or admin",
            "/api/memes/{meme_id}/rate": "POST - Rate a meme from 1 to 5, DELETE - Remove your rating (login required)",
            "/api/admin/users": "GET - List users (admin only)",
            "/api/admin/users/{user_id}/ban": "PATCH - Ban or unban a user (admin only)",
        }
    }
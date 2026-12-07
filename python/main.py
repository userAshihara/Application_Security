import re
import pymysql
from fastapi import FastAPI, Cookie, Depends, HTTPException, Query, Response
from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime, timedelta, timezone
from security import hash_password, verify_password, generate_activation_token, generate_random_token, hash_token
from db import get_connection
from fastapi.middleware.cors import CORSMiddleware

###############################################################################
### App initialization & configuration                                      ###
###############################################################################

app = FastAPI(title="User Registration API", description="API for user registration and activation", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

###############################################################################
### Security & application constants                                        ###
###############################################################################

ENFORCE_DOMAIN_WHITELIST = False
ALLOWED_DOMAINS = {"student.put.poznan.pl"}

PASSWORD_MIN_LENGTH = 8
BCRYPT_MAX_BYTES = 72

SESSION_COOKIE_NAME = "session_id"
SESSION_IDLE_TIMEOUT = timedelta(minutes=30)
SESSION_ABSOLUTE_TIMEOUT = timedelta(hours=24)
RESET_TOKEN_VALIDITY = timedelta(minutes=15)
COOKIE_SECURE = False  # set to True in production (HTTPS)
RESET_LINK_BASE = "http://localhost:5500/?token="

# Used when the email is unknown or the account is inactive: bcrypt still runs,
# so the response time does not reveal the account
DUMMY_HASH = hash_password("dummy-password-for-timing")

###############################################################################
### Pydantic models                                                         ###
###############################################################################

class RegisterRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN_LENGTH)

    @field_validator("first_name", "last_name")
    @classmethod
    def strip_and_check_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Error : These fields cannot be empty")
        return value

    @field_validator("password")
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        errors = []
        if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
            errors.append(f"maximum {BCRYPT_MAX_BYTES} octets")
        if not re.search(r"[a-z]", value):
            errors.append("At least one lowercase letter")
        if not re.search(r"[A-Z]", value):
            errors.append("At least one uppercase letter")
        if not re.search(r"[0-9]", value):
            errors.append("At least one digit")
        if not re.search(r"[^A-Za-z0-9]", value):
            errors.append("At least one special character")
        if errors:
            raise ValueError("Password too weak : " + ", ".join(errors))
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class ResetRequest(BaseModel):
    email: EmailStr


class ResetConfirm(BaseModel):
    token: str = Field(min_length=20, max_length=100)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        errors = []
        if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
            errors.append(f"maximum {BCRYPT_MAX_BYTES} octets")
        if not re.search(r"[a-z]", value):
            errors.append("At least one lowercase letter")
        if not re.search(r"[A-Z]", value):
            errors.append("At least one uppercase letter")
        if not re.search(r"[0-9]", value):
            errors.append("At least one digit")
        if not re.search(r"[^A-Za-z0-9]", value):
            errors.append("At least one special character")
        if errors:
            raise ValueError("Password too weak : " + ", ".join(errors))
        return value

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
                       u.id AS user_id, u.first_name, u.last_name, u.email
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.session_token_hash = %s AND u.is_active = TRUE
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
    }

###############################################################################
### Root endpoint                                                           ###
###############################################################################

@app.get("/")
async def root():
    return {
        "message": "User Registration API",
        "endpoints": {
            "/api/register": "POST - Register a new user",
            "/api/activate": "GET  - Activate a user account with a token",
            "/api/login": "POST - Log in (sets the session cookie)",
            "/api/logout": "POST - Log out (deletes the session)",
            "/api/me": "GET  - Current user (requires the session cookie)",
            "/api/password-reset/request": "POST - Request a password reset link",
            "/api/password-reset/verify": "GET  - Check a password reset token",
            "/api/password-reset/confirm": "POST - Set a new password with a reset token",
        }
    }


###############################################################################
### Registration & account activation endpoints                             ###
###############################################################################

from fastapi import HTTPException, Response
import pymysql

@app.post("/api/register", status_code=201)
def register(data: RegisterRequest, response: Response):
    email = data.email.lower()
    check_domain(email)

    password_hash = hash_password(data.password)
    token, token_hash, expires_at = generate_activation_token()
    expires_naive = expires_at.replace(tzinfo=None)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            try:
                cursor.execute(
                    """
                    INSERT INTO users
                        (first_name, last_name, email, password_hash,
                         is_active, activation_token_hash, token_expires_at)
                    VALUES (%s, %s, %s, %s, FALSE, %s, %s)
                    """,
                    (
                        data.first_name,
                        data.last_name,
                        email,
                        password_hash,
                        token_hash,
                        expires_naive,
                    ),
                )
                message = "Account created. Check the server console for the activation link."

            except pymysql.err.IntegrityError as e:
                conn.rollback()
                if not (e.args[0] == 1062 and "'email'" in str(e.args[1])):
                    raise

                cursor.execute(
                    """
                    UPDATE users
                    SET first_name = %s,
                        last_name = %s,
                        password_hash = %s,
                        activation_token_hash = %s,
                        token_expires_at = %s
                    WHERE email = %s AND is_active = FALSE
                    """,
                    (
                        data.first_name,
                        data.last_name,
                        password_hash,
                        token_hash,
                        expires_naive,
                        email,
                    ),
                )

                if cursor.rowcount == 0:
                    raise HTTPException(status_code=409, detail="Email already in use")

                response.status_code = 200
                message = "Account pending activation. A new activation link has been generated."

        conn.commit()
    except HTTPException:
        raise
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    # Send email (from the console)
    activation_link = f"http://localhost:5500/?activate={token}"
    print("=" * 60)
    print("Activation link (simulation) :", activation_link)
    print("=" * 60)

    return {"message": message}


@app.get("/api/activate")
def activate(token: str = Query(min_length=20, max_length=100)):
    token_hash = hash_token(token)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, token_expires_at
                FROM users
                WHERE activation_token_hash = %s
                """,
                (token_hash,),
            )
            user = cursor.fetchone()

            if user is None:
                raise HTTPException(status_code=400, detail="Invalid activation link")

            now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
            if user["token_expires_at"] is None or user["token_expires_at"] < now_utc:
                raise HTTPException(status_code=410, detail="Activation link expired")

            cursor.execute(
                """
                UPDATE users
                SET is_active = TRUE,
                    activation_token_hash = NULL,
                    token_expires_at = NULL
                WHERE id = %s AND activation_token_hash = %s
                """,
                (user["id"], token_hash),
            )
            if cursor.rowcount != 1:
                raise HTTPException(status_code=400, detail="Invalid activation link")

        conn.commit()
    finally:
        conn.close()

    return {"message": "Account activated. You can now log in."}


###############################################################################
### Authentication & session management endpoints                           ###
###############################################################################

@app.post("/api/login")
def login(data: LoginRequest, response: Response):
    email = data.email.lower()

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, password_hash
                FROM users
                WHERE email = %s AND is_active = TRUE
                """,
                (email,),
            )
            user = cursor.fetchone()

            # bcrypt always runs, even for an unknown or inactive account (same response time)
            stored_hash = user["password_hash"] if user else DUMMY_HASH
            password_ok = (
                len(data.password.encode("utf-8")) <= BCRYPT_MAX_BYTES
                and verify_password(data.password, stored_hash)
            )
            # Same answer for unknown email, inactive account and wrong password
            if user is None or not password_ok:
                raise HTTPException(status_code=401, detail="Invalid email or password")

            session_token, session_hash = generate_random_token()
            now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
            cursor.execute(
                """
                INSERT INTO sessions (user_id, session_token_hash, expires_at, created_at)
                VALUES (%s, %s, %s, %s)
                """,
                (user["id"], session_hash, now_utc + SESSION_IDLE_TIMEOUT, now_utc),
            )
            cursor.execute(
                "UPDATE users SET last_login = %s WHERE id = %s",
                (now_utc, user["id"]),
            )
        conn.commit()
    finally:
        conn.close()

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        max_age=int(SESSION_ABSOLUTE_TIMEOUT.total_seconds()),
        path="/",
    )
    return {"message": "Logged in"}


@app.post("/api/logout")
def logout(response: Response, session_id: str | None = Cookie(default=None)):
    if session_id is not None:
        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        conn = get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id
                    FROM sessions
                    WHERE session_token_hash = %s AND expires_at > %s
                    """,
                    (hash_token(session_id), now_utc),
                )
                session = cursor.fetchone()
                if session is not None:
                    cursor.execute("DELETE FROM sessions WHERE id = %s", (session["id"],))
            conn.commit()
        finally:
            conn.close()

    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )
    return {"message": "Logged out"}


@app.get("/api/me")
def me(user: dict = Depends(get_current_user)):
    return user

###############################################################################
### Password reset endpoints                                                ###
###############################################################################

@app.post("/api/password-reset/request")
def request_password_reset(data: ResetRequest):
    email = data.email.lower()

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM users WHERE email = %s AND is_active = TRUE",
                (email,),
            )
            user = cursor.fetchone()

            if user is not None:
                reset_token, reset_token_hash = generate_random_token()
                now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

                cursor.execute(
                    """
                    INSERT INTO password_resets (user_id, reset_token_hash, expires_at, created_at, already_use)
                    VALUES (%s, %s, %s, %s, FALSE)
                    """,
                    (user["id"], reset_token_hash, now_utc + RESET_TOKEN_VALIDITY, now_utc),
                )

                print("=" * 60)
                print("Reset link (simulation) :", RESET_LINK_BASE + reset_token)
                print("=" * 60)
        conn.commit()
    finally:
        conn.close()

    # Same answer whether or not the email exists
    return {"message": "If this email is registered, a reset link has been generated."}


@app.get("/api/password-reset/verify")
def verify_password_reset(token: str = Query(min_length=20, max_length=100)):
    token_hash = hash_token(token)
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT pr.id, pr.expires_at, pr.already_use
                FROM password_resets pr
                JOIN users u ON u.id = pr.user_id
                WHERE pr.reset_token_hash = %s AND u.is_active = TRUE
                """,
                (token_hash,),
            )
            reset = cursor.fetchone()

            if reset is None or reset["already_use"]:
                raise HTTPException(status_code=400, detail="Invalid reset link")

            if reset["expires_at"] < now_utc:
                cursor.execute(
                    "UPDATE password_resets SET already_use = TRUE WHERE id = %s",
                    (reset["id"],),
                )
                conn.commit()
                raise HTTPException(status_code=410, detail="Reset link expired")
    finally:
        conn.close()

    return {"message": "Reset link is valid."}


@app.post("/api/password-reset/confirm")
def confirm_password_reset(data: ResetConfirm):
    token_hash = hash_token(data.token)
    new_password_hash = hash_password(data.new_password)
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT pr.id, pr.user_id, pr.expires_at, pr.already_use
                FROM password_resets pr
                JOIN users u ON u.id = pr.user_id
                WHERE pr.reset_token_hash = %s AND u.is_active = TRUE
                """,
                (token_hash,),
            )
            reset = cursor.fetchone()

            if reset is None or reset["already_use"]:
                raise HTTPException(status_code=400, detail="Invalid reset link")

            if reset["expires_at"] < now_utc:
                cursor.execute(
                    "UPDATE password_resets SET already_use = TRUE WHERE id = %s",
                    (reset["id"],),
                )
                conn.commit()
                raise HTTPException(status_code=410, detail="Reset link expired")

            # Single use: only one request can change already_use from FALSE to TRUE
            cursor.execute(
                "UPDATE password_resets SET already_use = TRUE WHERE id = %s AND already_use = FALSE",
                (reset["id"],),
            )
            if cursor.rowcount != 1:
                raise HTTPException(status_code=400, detail="Invalid reset link")

            cursor.execute(
                "UPDATE users SET password_hash = %s WHERE id = %s",
                (new_password_hash, reset["user_id"]),
            )
            # Revoke every active session of this user
            cursor.execute("DELETE FROM sessions WHERE user_id = %s", (reset["user_id"],))
        conn.commit()
    finally:
        conn.close()

    return {"message": "Password updated. You can now log in."}
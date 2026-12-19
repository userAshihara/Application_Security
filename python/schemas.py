import re
from pydantic import BaseModel, EmailStr, Field, field_validator
from config import (
    PASSWORD_MIN_LENGTH,
    BCRYPT_MAX_BYTES,
    COMMENT_MAX_LENGTH,
    RATING_MIN_SCORE,
    RATING_MAX_SCORE,
)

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
### Meme, comment, rating & admin models                                    ###
###############################################################################

class CommentRequest(BaseModel):
    content: str = Field(min_length=1, max_length=COMMENT_MAX_LENGTH)

    @field_validator("content")
    @classmethod
    def strip_and_check(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Comment cannot be empty")
        return value


class RatingRequest(BaseModel):
    score: int = Field(ge=RATING_MIN_SCORE, le=RATING_MAX_SCORE)


class BanRequest(BaseModel):
    is_banned: bool
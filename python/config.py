from datetime import timedelta
from pathlib import Path
from security import hash_password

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
### Meme, comment, rating & upload constants                                ###
###############################################################################

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
MEME_TITLE_MAX_LENGTH = 150
COMMENT_MAX_LENGTH = 500
RATING_MIN_SCORE = 1
RATING_MAX_SCORE = 5
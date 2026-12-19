import uuid

from fastapi import HTTPException, UploadFile
from config import UPLOAD_DIR, MAX_UPLOAD_BYTES, ALLOWED_IMAGE_EXTENSIONS


def detect_image_type(data: bytes) -> str | None:
    """Read the first bytes of the file (magic bytes) to find its real type.

    The name and the Content-Type sent by the browser can be faked,
    but the first bytes of the file are harder to fake.
    """
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


async def save_meme_image(file: UploadFile) -> tuple[str, str]:
    """Check the uploaded image, save it under a random name, return (filename, mime_type)."""
    # Read one byte more than the limit: if we get it, the file is too big
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File too large (5 MB max)")
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")

    mime_type = detect_image_type(data)
    if mime_type is None:
        raise HTTPException(status_code=415, detail="Unsupported file type (JPEG, PNG or WEBP only)")

    # Random name: the user's file name is never used on disk
    filename = uuid.uuid4().hex + ALLOWED_IMAGE_EXTENSIONS[mime_type]
    (UPLOAD_DIR / filename).write_bytes(data)
    return filename, mime_type


def delete_meme_image(filename: str) -> None:
    # The filename comes from the database, never from the user's request
    (UPLOAD_DIR / filename).unlink(missing_ok=True)
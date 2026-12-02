import io

import pytesseract
from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.config import settings

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/jpg"}
ALLOWED_EXT = (".jpg", ".jpeg", ".png")
MAX_PIXELS = 25_000_000


class OcrError(ValueError):
    pass


class OcrUnavailable(RuntimeError):
    pass


async def read_validated_image(file: UploadFile) -> Image.Image:
    name = (file.filename or "").lower()
    if not name.endswith(ALLOWED_EXT) or (file.content_type or "").lower() not in ALLOWED_TYPES:
        raise OcrError("Only JPG, JPEG and PNG images are allowed.")
    limit = settings.max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise OcrError(f"Image is larger than {settings.max_upload_mb} MB.")
    if not data:
        raise OcrError("The uploaded file is empty.")
    try:
        Image.open(io.BytesIO(data)).verify()  # checks the real file content, not just the extension
        img = Image.open(io.BytesIO(data))
        if img.width * img.height > MAX_PIXELS:
            raise OcrError("Image dimensions are too large.")
        img.load()
        return img
    except (UnidentifiedImageError, OSError):
        raise OcrError("The file is not a valid image.")


def extract_text(img: Image.Image) -> str:
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
    try:
        text = pytesseract.image_to_string(img.convert("RGB"))
    except pytesseract.TesseractNotFoundError:
        raise OcrUnavailable("Tesseract OCR is not installed on the server.")
    text = " ".join(text.split())
    if len(text) < 20:
        raise OcrError("Not enough readable text was found in the image.")
    return text

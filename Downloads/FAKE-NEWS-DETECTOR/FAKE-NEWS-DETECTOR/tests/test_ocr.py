import io
import shutil

import pytest
from PIL import Image, ImageDraw, ImageFont

from conftest import REAL_TEXT

HAS_TESSERACT = shutil.which("tesseract") is not None


def make_png(text=None, size=(900, 160)):
    img = Image.new("RGB", size, "white")
    if text:
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
        except OSError:
            font = ImageFont.load_default()
        ImageDraw.Draw(img).text((10, 40), text, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def post(client, auth, data, name="shot.png", ctype="image/png", **form):
    return client.post("/api/news/analyze-image", files={"file": (name, data, ctype)}, data=form, headers=auth)


def test_rejects_wrong_extension_and_type(client, auth):
    assert post(client, auth, b"x", "a.gif", "image/gif").status_code == 422
    assert post(client, auth, b"x", "a.png", "text/plain").status_code == 422


def test_rejects_fake_image_content(client, auth):
    assert post(client, auth, b"this is not an image", "a.png", "image/png").status_code == 422


def test_rejects_oversized_file(client, auth):
    from app.config import settings
    settings.max_upload_mb = 1
    try:
        assert post(client, auth, b"0" * (1024 * 1024 + 10)).status_code == 422
    finally:
        settings.max_upload_mb = 5


def test_requires_auth(client):
    r = client.post("/api/news/analyze-image", files={"file": ("a.png", make_png(), "image/png")})
    assert r.status_code == 401


@pytest.mark.skipif(not HAS_TESSERACT, reason="tesseract not installed")
def test_ocr_extracts_text_then_analyses(client, auth):
    png = make_png("ministry officials announced report committee statement")
    r = post(client, auth, png)
    assert r.status_code == 200 and "ministry" in r.json()["text"].lower()
    r2 = post(client, auth, png, extract_only="false")
    assert r2.status_code == 200 and r2.json()["source_type"] == "image"


@pytest.mark.skipif(not HAS_TESSERACT, reason="tesseract not installed")
def test_blank_image_has_no_text(client, auth):
    assert post(client, auth, make_png()).status_code == 422


def test_missing_tesseract_gives_503(client, auth, monkeypatch):
    import pytesseract
    from app.services import ocr_service

    def boom(*a, **k):
        raise pytesseract.TesseractNotFoundError()

    monkeypatch.setattr(ocr_service.pytesseract, "image_to_string", boom)
    assert post(client, auth, make_png("hello")).status_code == 503


def test_image_text_can_be_edited_and_analysed(client, auth):
    r = client.post("/api/news/analyze", json={"text": REAL_TEXT, "source_type": "image"}, headers=auth)
    assert r.status_code == 201 and r.json()["source_type"] == "image"

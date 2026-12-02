import math
import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response

from app.database.mongo import get_db, serialize, to_oid
from app.middleware.auth import get_current_user
from app.schemas.schemas import AnalyzeTextIn, AnalyzeUrlIn
from app.services import analysis, ocr_service, pdf_service, url_service
from app.services.ml_service import ModelNotTrainedError

router = APIRouter(prefix="/api/news", tags=["News"])

MODEL_MISSING = "The ML model has not been trained yet. Run ml_model/train.py and restart the backend."


def _run(user, **kwargs):
    try:
        return analysis.run_analysis(user["id"], **kwargs)
    except ModelNotTrainedError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, MODEL_MISSING)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.post("/analyze", status_code=201)
def analyze(body: AnalyzeTextIn, user: dict = Depends(get_current_user)):
    return _run(user, text=body.text, headline=(body.headline or "").strip() or None, source_type=body.source_type)


@router.post("/analyze-url", status_code=201)
def analyze_url(body: AnalyzeUrlIn, user: dict = Depends(get_current_user)):
    try:
        article = url_service.fetch_article(body.url)
    except url_service.UrlError as exc:
        raise HTTPException(422, str(exc))
    return _run(user, text=article["text"], headline=article["title"] or None, source_url=article["url"],
                source_type="url", https=article["https"])


@router.post("/analyze-image")
async def analyze_image(file: UploadFile = File(...), extract_only: bool = Form(True), user: dict = Depends(get_current_user)):
    """Default: only run OCR and return the text so the user can review/edit it first."""
    try:
        img = await ocr_service.read_validated_image(file)
        text = ocr_service.extract_text(img)
    except ocr_service.OcrError as exc:
        raise HTTPException(422, str(exc))
    except ocr_service.OcrUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    if extract_only:
        return {"text": text}
    return _run(user, text=text, source_type="image")


def _own(analysis_id: str, user: dict) -> dict:
    oid = to_oid(analysis_id)
    doc = get_db().news_analysis.find_one({"_id": oid, "user_id": user["id"]}) if oid else None
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")
    return doc


@router.get("/history")
def history(page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50), q: str | None = Query(None, max_length=100),
            classification: str | None = Query(None, pattern="^(Likely Real|Likely Fake|Inconclusive)$"),
            date_from: str | None = None, date_to: str | None = None, user: dict = Depends(get_current_user)):
    flt: dict = {"user_id": user["id"]}
    if q:
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        flt["$or"] = [{"input_text": rx}, {"headline": rx}, {"source_url": rx}]
    if classification:
        flt["prediction"] = classification
    try:
        rng = {}
        if date_from:
            rng["$gte"] = datetime.fromisoformat(date_from)
        if date_to:
            rng["$lt"] = datetime.fromisoformat(date_to) + timedelta(days=1)
    except ValueError:
        raise HTTPException(422, "Dates must be in YYYY-MM-DD format")
    if rng:
        flt["created_at"] = rng
    col = get_db().news_analysis
    total = col.count_documents(flt)
    docs = col.find(flt, {"keywords": 0, "explanation": 0, "limitations": 0, "fact_check": 0, "suspicious_patterns": 0}) \
        .sort("created_at", -1).skip((page - 1) * page_size).limit(page_size)
    items = []
    for d in docs:
        s = serialize(d)
        s["input_text"] = s["input_text"][:240]
        items.append(s)
    return {"items": items, "total": total, "page": page, "pages": max(1, math.ceil(total / page_size))}


@router.get("/history/{analysis_id}")
def history_item(analysis_id: str, user: dict = Depends(get_current_user)):
    return serialize(_own(analysis_id, user))


@router.delete("/history/{analysis_id}")
def delete_item(analysis_id: str, user: dict = Depends(get_current_user)):
    doc = _own(analysis_id, user)
    get_db().news_analysis.delete_one({"_id": doc["_id"]})
    return {"message": "Deleted"}


@router.get("/history/{analysis_id}/report")
def report(analysis_id: str, user: dict = Depends(get_current_user)):
    pdf = pdf_service.build_report(serialize(_own(analysis_id, user)))
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="analysis-{analysis_id}.pdf"'})

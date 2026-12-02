from collections import Counter, defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends

from app.database.mongo import get_db, serialize, utcnow
from app.middleware.auth import get_current_user
from app.services import ml_service

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

CLASSES = ("Likely Real", "Likely Fake", "Inconclusive")


def model_summary() -> dict | None:
    meta = ml_service.model_info()
    if not meta:
        return None
    return {"model_name": meta["model_name"], "model_version": meta["model_version"], "dataset": meta["dataset"],
            "trained_at": meta["trained_at"], "n_samples": meta["n_samples"], "n_test": meta["n_test"],
            "metrics": {k: meta["metrics"][k] for k in ("accuracy", "precision", "recall", "f1")},
            "confusion_matrix": meta["metrics"]["confusion_matrix"], "all_models": meta.get("all_models", {})}


def counts_for(flt: dict) -> dict:
    col = get_db().news_analysis
    out = {"total": col.count_documents(flt)}
    for c in CLASSES:
        out[c] = col.count_documents({**flt, "prediction": c})
    return out


@router.get("/stats")
def stats(user: dict = Depends(get_current_user)):
    flt = {"user_id": user["id"]}
    c = counts_for(flt)
    recent = get_db().news_analysis.find(flt, {"keywords": 0, "explanation": 0, "limitations": 0, "fact_check": 0,
                                                "suspicious_patterns": 0}).sort("created_at", -1).limit(5)
    items = []
    for d in recent:
        s = serialize(d)
        s["input_text"] = s["input_text"][:140]
        items.append(s)
    return {"total": c["total"], "likely_real": c["Likely Real"], "likely_fake": c["Likely Fake"],
            "inconclusive": c["Inconclusive"], "recent": items, "model": model_summary()}


def series(flt: dict) -> dict:
    now = utcnow()
    start_day = (now - timedelta(days=13)).replace(hour=0, minute=0, second=0, microsecond=0)
    docs = list(get_db().news_analysis.find({**flt, "created_at": {"$gte": now - timedelta(days=366)}},
                                            {"prediction": 1, "created_at": 1}))
    daily = []
    by_day = defaultdict(Counter)
    by_month = Counter()
    for d in docs:
        by_month[d["created_at"].strftime("%Y-%m")] += 1
        if d["created_at"] >= start_day:
            by_day[d["created_at"].date().isoformat()][d["prediction"]] += 1
    for i in range(14):
        day = (start_day + timedelta(days=i)).date().isoformat()
        cnt = by_day.get(day, Counter())
        daily.append({"date": day, "real": cnt["Likely Real"], "fake": cnt["Likely Fake"],
                      "inconclusive": cnt["Inconclusive"], "count": sum(cnt.values())})
    monthly = []
    y, m = now.year, now.month
    for _ in range(12):
        monthly.append({"month": f"{y}-{m:02d}", "count": by_month.get(f"{y}-{m:02d}", 0)})
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    monthly.reverse()
    c = counts_for(flt)
    return {"daily": daily, "monthly": monthly,
            "distribution": [{"name": k, "value": c[k]} for k in CLASSES]}


@router.get("/charts")
def charts(user: dict = Depends(get_current_user)):
    return series({"user_id": user["id"]})


@router.get("/public")
def public_stats():
    """Platform-wide totals for the landing page (no personal data)."""
    db = get_db()
    m = model_summary()
    return {"total_analyses": db.news_analysis.count_documents({}), "total_users": db.users.count_documents({}),
            "model": {"model_name": m["model_name"], "accuracy": m["metrics"]["accuracy"], "f1": m["metrics"]["f1"],
                      "dataset": m["dataset"]} if m else None}

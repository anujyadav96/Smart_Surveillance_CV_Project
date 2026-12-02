"""Optional Google Fact Check Tools lookup. Missing results never imply a claim is false."""
import requests

from app.config import settings
from app.database.mongo import get_db, utcnow

API = "https://factchecktools.googleapis.com/v1alpha1/claims:search"


def search_claims(query: str, limit: int = 5) -> dict:
    if not settings.google_factcheck_api_key:
        return {"configured": False, "matches": [],
                "message": "Fact-check lookup is not configured (no Google Fact Check API key)."}
    try:
        resp = requests.get(API, params={"query": query[:300], "key": settings.google_factcheck_api_key,
                                         "pageSize": limit, "languageCode": "en"}, timeout=8)
        resp.raise_for_status()
        claims = resp.json().get("claims", [])
    except (requests.RequestException, ValueError):
        return {"configured": True, "matches": [], "error": True,
                "message": "The fact-check service could not be reached. Try again later."}
    matches = []
    for c in claims:
        for review in c.get("claimReview", [])[:1]:
            matches.append({
                "claim": c.get("text", ""),
                "claimant": c.get("claimant"),
                "source": (review.get("publisher") or {}).get("name", "Unknown publisher"),
                "rating": review.get("textualRating", "Unrated"),
                "article_url": review.get("url", ""),
                "publication_date": review.get("reviewDate") or c.get("claimDate"),
            })
    if matches:
        db = get_db()
        for m in matches:
            db.fact_checks.update_one({"article_url": m["article_url"], "claim": m["claim"]},
                                      {"$set": {**m, "cached_at": utcnow()}}, upsert=True)
    return {"configured": True, "matches": matches,
            "message": None if matches else "No matching fact-check found"}

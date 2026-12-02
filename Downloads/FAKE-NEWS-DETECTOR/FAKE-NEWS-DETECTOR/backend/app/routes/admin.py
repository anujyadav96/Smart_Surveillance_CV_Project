import math
import re

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database.mongo import get_db, serialize, to_oid
from app.middleware.auth import require_admin
from app.routes.dashboard import counts_for, model_summary, series
from app.schemas.schemas import RoleUpdateIn

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/users")
def users(page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50), q: str | None = Query(None, max_length=100),
          admin: dict = Depends(require_admin)):
    db = get_db()
    flt = {}
    if q:
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        flt["$or"] = [{"name": rx}, {"email": rx}]
    total = db.users.count_documents(flt)
    items = []
    for u in db.users.find(flt, {"hashed_password": 0}).sort("created_at", -1).skip((page - 1) * page_size).limit(page_size):
        s = serialize(u)
        s["analysis_count"] = db.news_analysis.count_documents({"user_id": s["id"]})
        items.append(s)
    return {"items": items, "total": total, "page": page, "pages": max(1, math.ceil(total / page_size))}


@router.patch("/users/{user_id}")
def update_role(user_id: str, body: RoleUpdateIn, admin: dict = Depends(require_admin)):
    if user_id == admin["id"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot change your own role")
    res = get_db().users.update_one({"_id": to_oid(user_id)}, {"$set": {"role": body.role}})
    if not res.matched_count:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return {"message": "Role updated"}


@router.delete("/users/{user_id}")
def delete_user(user_id: str, admin: dict = Depends(require_admin)):
    if user_id == admin["id"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot delete your own account here")
    db = get_db()
    res = db.users.delete_one({"_id": to_oid(user_id)})
    if not res.deleted_count:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    db.news_analysis.delete_many({"user_id": user_id})
    return {"message": "User and their analyses deleted"}


@router.get("/stats")
def stats(admin: dict = Depends(require_admin)):
    db = get_db()
    c = counts_for({})
    return {"total_users": db.users.count_documents({}), "total_admins": db.users.count_documents({"role": "admin"}),
            "total_analyses": c["total"], "likely_real": c["Likely Real"], "likely_fake": c["Likely Fake"],
            "inconclusive": c["Inconclusive"], "charts": series({}), "model": model_summary(),
            "fact_checks_cached": db.fact_checks.count_documents({})}

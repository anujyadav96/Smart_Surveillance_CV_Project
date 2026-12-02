import logging

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import DuplicateKeyError

from app.config import settings
from app.database.mongo import get_db, serialize, utcnow
from app.middleware.auth import get_current_user
from app.schemas.schemas import (ChangePasswordIn, ForgotPasswordIn, LoginIn, ProfileUpdateIn,
                                 RegisterIn, ResetPasswordIn)
from app.services import security

router = APIRouter(prefix="/api/auth", tags=["Auth"])
log = logging.getLogger("fnd.auth")


def public_user(user: dict) -> dict:
    return {k: user[k] for k in ("id", "name", "email", "role", "created_at") if k in user}


def token_response(user: dict) -> dict:
    return {"access_token": security.create_access_token(user["id"], user["role"]), "token_type": "bearer",
            "user": public_user(user)}


@router.post("/register", status_code=201)
def register(body: RegisterIn):
    email = body.email.lower()
    role = "admin" if settings.admin_email and email == settings.admin_email.lower() else "user"
    doc = {"name": body.name, "email": email, "hashed_password": security.hash_password(body.password),
           "role": role, "created_at": utcnow()}
    try:
        res = get_db().users.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    doc["_id"] = res.inserted_id
    return token_response(serialize(doc))


@router.post("/login")
def login(body: LoginIn):
    user = get_db().users.find_one({"email": body.email.lower()})
    # same message for unknown e-mail and wrong password (no account enumeration)
    if not user or not security.verify_password(body.password, user["hashed_password"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    return token_response(serialize(user))


@router.get("/profile")
def profile(user: dict = Depends(get_current_user)):
    count = get_db().news_analysis.count_documents({"user_id": user["id"]})
    return {**public_user(user), "analysis_count": count}


@router.put("/profile")
def update_profile(body: ProfileUpdateIn, user: dict = Depends(get_current_user)):
    from app.database.mongo import to_oid
    get_db().users.update_one({"_id": to_oid(user["id"])}, {"$set": {"name": body.name.strip()}})
    return {**public_user(user), "name": body.name.strip()}


@router.post("/change-password")
def change_password(body: ChangePasswordIn, user: dict = Depends(get_current_user)):
    from app.database.mongo import to_oid
    if not security.verify_password(body.current_password, user["hashed_password"]):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    get_db().users.update_one({"_id": to_oid(user["id"])},
                              {"$set": {"hashed_password": security.hash_password(body.new_password)}})
    return {"message": "Password updated"}


@router.post("/forgot-password")
def forgot_password(body: ForgotPasswordIn):
    """Creates a single-use reset token. Without an e-mail service the link is only exposed in development."""
    generic = {"message": "If an account exists for this email, a reset link has been prepared."}
    user = get_db().users.find_one({"email": body.email.lower()})
    if not user:
        return generic
    token, token_hash = security.new_reset_token()
    from datetime import timedelta
    get_db().password_resets.insert_one({"user_id": str(user["_id"]), "token_hash": token_hash,
                                         "expires_at": utcnow() + timedelta(minutes=30), "used": False})
    link = f"{settings.frontend_url}/reset-password?token={token}"
    if settings.is_production:
        log.info("Password reset requested for user %s (no e-mail provider configured)", user["_id"])
        return generic
    log.info("DEV password reset link: %s", link)
    return {**generic, "dev_reset_link": link}


@router.post("/reset-password")
def reset_password(body: ResetPasswordIn):
    from app.database.mongo import to_oid
    db = get_db()
    rec = db.password_resets.find_one({"token_hash": security.hash_reset_token(body.token), "used": False})
    if not rec or rec["expires_at"] < utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This reset link is invalid or has expired")
    db.users.update_one({"_id": to_oid(rec["user_id"])},
                        {"$set": {"hashed_password": security.hash_password(body.new_password)}})
    db.password_resets.update_one({"_id": rec["_id"]}, {"$set": {"used": True}})
    return {"message": "Password reset. You can now log in."}

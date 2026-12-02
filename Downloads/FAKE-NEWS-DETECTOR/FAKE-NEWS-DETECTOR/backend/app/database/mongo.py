import logging
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ASCENDING, DESCENDING, MongoClient

from app.config import settings

log = logging.getLogger("fnd.db")
_client = None


def get_client():
    global _client
    if _client is None:
        _client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    return _client


def set_client(client) -> None:
    """Used by tests to inject an in-memory client."""
    global _client
    _client = client


def get_db():
    return get_client()[settings.mongodb_db]


def init_indexes() -> None:
    db = get_db()
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.news_analysis.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.fact_checks.create_index([("article_url", ASCENDING)])
    db.password_resets.create_index([("token_hash", ASCENDING)])


def ping() -> bool:
    try:
        get_client().admin.command("ping")
        return True
    except Exception as exc:  # noqa: BLE001
        log.warning("MongoDB ping failed: %s", exc)
        return False


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)  # stored as naive UTC


def to_oid(value: str):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def iso(dt) -> str | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc).isoformat() if dt.tzinfo is None else dt.isoformat()


def serialize(doc: dict | None) -> dict | None:
    if doc is None:
        return None
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    for k, v in list(out.items()):
        if isinstance(v, ObjectId):
            out[k] = str(v)
        elif isinstance(v, datetime):
            out[k] = iso(v)
    return out

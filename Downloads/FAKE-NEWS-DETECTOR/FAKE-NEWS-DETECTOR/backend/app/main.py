import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import mongo
from app.middleware.rate_limit import rate_limit_middleware
from app.routes import admin, auth, dashboard, fact_check, news
from app.services import ml_service

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("fnd")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.is_production and settings.jwt_secret in ("change-me", ""):
        raise RuntimeError("Set a strong JWT_SECRET before running in production.")
    try:
        mongo.init_indexes()
    except Exception as exc:  # noqa: BLE001
        log.warning("Could not reach MongoDB at startup: %s", exc)
    if ml_service.model_info() is None:
        log.warning("No trained model found at %s. Run ml_model/train.py", settings.model_path)
    yield


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan,
              description="REST API for the Fake News Detector. Predictions are model classifications, not fact verification.")

app.middleware("http")(rate_limit_middleware)  # added first -> CORS stays outermost
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

for r in (auth.router, news.router, dashboard.router, fact_check.router, admin.router):
    app.include_router(r)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


@app.get("/api/health", tags=["System"])
def health():
    from datetime import datetime, timezone
    return {"status": "ok", "service": settings.app_name, "version": settings.app_version,
            "environment": settings.environment, "database": "up" if mongo.ping() else "down",
            "model_loaded": ml_service.model_info() is not None,
            "timestamp": datetime.now(timezone.utc).isoformat()}

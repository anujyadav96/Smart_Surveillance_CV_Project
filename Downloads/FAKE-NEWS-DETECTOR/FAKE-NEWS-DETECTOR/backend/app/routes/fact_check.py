from fastapi import APIRouter, Depends

from app.middleware.auth import get_current_user
from app.schemas.schemas import FactCheckIn
from app.services import factcheck_service

router = APIRouter(prefix="/api/fact-check", tags=["Fact check"])


@router.post("/search")
def search(body: FactCheckIn, user: dict = Depends(get_current_user)):
    return factcheck_service.search_claims(body.query.strip())

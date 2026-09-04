from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.dependencies import require_user
from app.api.schemas import RecommendationResponse
from app.domain.models import User
from app.infrastructure.database import get_db

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("/me", response_model=RecommendationResponse)
def personalized(
    request: Request,
    limit: int = Query(10, ge=1, le=50),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    cold_start, strategy, items = request.app.state.recommender.recommend(db, user.id, limit)
    return {"cold_start": cold_start, "strategy": strategy, "items": items}


@router.get("/popular", response_model=RecommendationResponse)
def popular(request: Request, limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    return {"cold_start": True, "strategy": "popular", "items": request.app.state.recommender.popular(db, limit)}

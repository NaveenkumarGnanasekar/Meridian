from fastapi import APIRouter, Depends

from app.security import require_roles

router = APIRouter(prefix="/rates", tags=["rates"], dependencies=[Depends(require_roles('officer', 'strategy'))])

@router.get("/")
def market_rates():
    """Competitor rates and win probability."""
    return {"items": [], "todo": "implement"}

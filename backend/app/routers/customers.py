from fastapi import APIRouter, Depends

from app.security import require_roles

router = APIRouter(prefix="/customers", tags=["customers"], dependencies=[Depends(require_roles('rm', 'branch_manager'))])

@router.get("/")
def call_list():
    """Cross-sell list and customer value tiers (reads predictions)."""
    return {"items": [], "todo": "implement"}

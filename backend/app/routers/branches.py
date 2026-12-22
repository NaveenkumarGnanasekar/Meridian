from fastapi import APIRouter, Depends

from app.security import require_roles

router = APIRouter(prefix="/branches", tags=["branches"], dependencies=[Depends(require_roles('branch_manager', 'regional_head'))])

@router.get("/")
def leaderboard():
    """Branch benchmarking (reads predictions and v_branch_monthly)."""
    return {"items": [], "todo": "implement"}

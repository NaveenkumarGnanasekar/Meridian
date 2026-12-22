from fastapi import APIRouter, Depends

from app.security import require_roles

router = APIRouter(prefix="/leads", tags=["leads"], dependencies=[Depends(require_roles('officer', 'branch_manager'))])

@router.get("/")
def list_leads():
    """Lead pipeline, filtered by branch."""
    return {"items": [], "todo": "implement"}

from fastapi import APIRouter, Depends

from app.security import require_roles

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_roles('admin', 'analyst'))])

@router.get("/")
def model_runs():
    """Users, audit log and model runs."""
    return {"items": [], "todo": "implement"}

from fastapi import APIRouter, Depends

from app.security import require_roles

router = APIRouter(prefix="/territory", tags=["territory"], dependencies=[Depends(require_roles('strategy'))])

@router.get("/")
def catchments():
    """Pincode demand and coverage gap."""
    return {"items": [], "todo": "implement"}

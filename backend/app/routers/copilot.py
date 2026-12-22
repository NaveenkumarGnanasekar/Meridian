from fastapi import APIRouter, Depends

from app.security import require_roles

router = APIRouter(prefix="/copilot", tags=["copilot"], dependencies=[Depends(require_roles('officer'))])

@router.get("/")
def ask():
    """Field co-pilot question. Calls agents/copilot."""
    return {"items": [], "todo": "implement"}

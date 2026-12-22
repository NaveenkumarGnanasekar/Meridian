from typing import Annotated

from fastapi import APIRouter, Depends

from app.roles import DASHBOARDS
from app.security import User, current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me")
def me(user: Annotated[User, Depends(current_user)]):
    """Return the current user and the dashboards they may open."""
    dashboards = [
        dashboard
        for dashboard, allowed_roles in DASHBOARDS.items()
        if user.role in allowed_roles
    ]
    return {
        "role": user.role,
        "branch_id": user.branch_id,
        "dashboards": dashboards,
    }

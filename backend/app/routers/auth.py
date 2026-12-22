from typing import Annotated

from fastapi import APIRouter, Depends

from app.roles import DASHBOARDS
from app.security import User, current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me")
def me(user: Annotated[User, Depends(current_user)]):
    """Return the current user and the dashboards they may open."""

    return {
        "role": user.role,
        "branch_id": user.branch_id,
        "dashboards": DASHBOARDS.get(user.role, []),
    }

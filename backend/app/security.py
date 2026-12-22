"""Authentication stub. DEV ONLY: reads X-Dev-Role / X-Dev-Branch headers.
TODO: replace with real login (password hash + JWT) before any real data is used."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException

from app.config import settings
from app.roles import ROLES


@dataclass
class User:
    role: str
    branch_id: int | None = None


def current_user(
    x_dev_role: str | None = Header(default=None),
    x_dev_branch: int | None = Header(default=None),
) -> User:
    if settings.env != "dev" or x_dev_role not in ROLES:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return User(role=x_dev_role, branch_id=x_dev_branch)


def require_roles(*allowed: str):
    def check(
        user: Annotated[User, Depends(current_user)]
    ) -> User:
        if user.role not in allowed:
            raise HTTPException(
                status_code=403,
                detail="Role not allowed",
            )
        return user

    return check

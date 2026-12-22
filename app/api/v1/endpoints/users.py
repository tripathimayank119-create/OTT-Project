"""User endpoints."""

from typing import List

from fastapi import APIRouter, Depends

from app.core.dependencies import get_admin, get_current_user, get_db
from app.schemas.user import UserRead, UserUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


def get_user_service(session=Depends(get_db)) -> UserService:
    return UserService(session)


@router.get("/me", response_model=UserRead)
async def get_me(current_user: dict = Depends(get_current_user), user_service: UserService = Depends(get_user_service)) -> UserRead:
    """Get the current user profile."""
    user = await user_service.get_me(current_user["id"])
    return UserRead.model_validate(user)


@router.put("/me", response_model=UserRead)
async def update_me(
    user_data: UserUpdate,
    current_user: dict = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> UserRead:
    """Update the current user profile."""
    user = await user_service.update_me(current_user["id"], user_data)
    return UserRead.model_validate(user)


@router.get("/", response_model=List[UserRead], dependencies=[Depends(get_admin)])
async def list_users(user_service: UserService = Depends(get_user_service)) -> List[UserRead]:
    """List all users (admin only)."""
    users = await user_service.list()
    return [UserRead.model_validate(u) for u in users]

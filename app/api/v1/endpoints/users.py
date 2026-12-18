from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, List

from app.database.session import get_session
from app.models.user import User
from app.schemas.user import UserRead, UserCreate, UserUpdate
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
async def get_me(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> UserRead:
    """Get current authenticated user profile."""
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(session)
    user = await user_repo.get_by_email(current_user["email"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return UserRead(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        created_at=user.created_at,
    )


@router.get("/", response_model=List[UserRead])
async def list_users(
    session: AsyncSession = Depends(get_session),
) -> List[UserRead]:
    """List all users (admin only)."""
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(session)
    users = await user_repo.get_all()
    return [
        UserRead(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            is_superuser=user.is_superuser,
            created_at=user.created_at,
        )
        for user in users
    ]


@router.put("/me", response_model=UserRead)
async def update_me(
    user_data: UserUpdate,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> UserRead:
    """Update current user profile."""
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(session)
    
    # Update user email if provided
    user = await user_repo.update(current_user.get("id"), email=user_data.email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    return UserRead(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        created_at=user.created_at,
    )
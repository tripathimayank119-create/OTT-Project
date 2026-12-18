from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any

from app.database.session import get_session
from app.schemas.user import UserCreate, UserLogin, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    session: AsyncSession = Depends(get_session),
) -> Dict[str, Any]:
    """Register a new user and return an access token."""
    auth_service = AuthService(session)
    return await auth_service.register(user_data)


@router.post("/login", response_model=Dict[str, Any])
async def login(
    user_data: UserLogin,
    session: AsyncSession = Depends(get_session),
) -> Dict[str, Any]:
    """Login and get JWT token."""
    auth_service = AuthService(session)
    return await auth_service.login(user_data)

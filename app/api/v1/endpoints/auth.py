"""
Authentication endpoints.
"""

from fastapi import APIRouter, HTTPException, status

from app.api.v1.deps import DBDep, CurrentUser
from app.schemas.user import (
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    UserCreate,
    UserResponse,
)
from app.services.user import get_user_service
from app.core.security import create_token_pair, verify_refresh_token


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: DBDep):
    """Register a new user."""
    user_service = get_user_service(db)
    
    existing = await user_service.get_by_email(data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    user = await user_service.create(data)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: DBDep):
    """Authenticate and get access tokens."""
    user_service = get_user_service(db)
    user = await user_service.authenticate(data.email, data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    tokens = create_token_pair(user.id)
    return TokenResponse(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        expires_in=tokens.expires_in,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(data: RefreshRequest, db: DBDep):
    """Refresh access token using refresh token."""
    payload = verify_refresh_token(data.refresh_token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )
    
    user_service = get_user_service(db)
    user = await user_service.get_by_id(int(payload.sub))
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    
    tokens = create_token_pair(user.id)
    return TokenResponse(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        expires_in=tokens.expires_in,
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: CurrentUser):
    """Get current user information."""
    return current_user


@router.post("/logout")
async def logout(current_user: CurrentUser):
    """Logout current user."""
    return {"message": "Successfully logged out"}

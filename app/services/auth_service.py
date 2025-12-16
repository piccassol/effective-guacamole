"""
Authentication service layer.
"""
from datetime import timedelta

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    verify_token,
)
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    UnauthorizedError,
)
from app.db.repositories.user import UserRepository
from app.models.user import User
from app.schemas import TokenResponse, UserCreate


class AuthService:
    """Service for authentication operations."""
    
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo
    
    async def register(self, user_in: UserCreate) -> User:
        """Register a new user."""
        # Check if email already exists
        if await self.user_repo.email_exists(user_in.email):
            raise ConflictError(f"Email {user_in.email} is already registered")
        
        # Create user
        user_data = {
            "email": user_in.email,
            "full_name": user_in.full_name,
            "hashed_password": hash_password(user_in.password),
        }
        
        return await self.user_repo.create(user_data)
    
    async def authenticate(self, email: str, password: str) -> User:
        """Authenticate a user by email and password."""
        user = await self.user_repo.get_by_email(email)
        
        if not user:
            raise UnauthorizedError("Invalid email or password")
        
        if not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        
        if not user.is_active:
            raise UnauthorizedError("Account is deactivated")
        
        return user
    
    async def login(self, email: str, password: str) -> TokenResponse:
        """Login and return tokens."""
        user = await self.authenticate(email, password)
        
        access_token = create_access_token(
            subject=user.id,
            extra_claims={"email": user.email},
        )
        refresh_token = create_refresh_token(subject=user.id)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
    
    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """Refresh access token using refresh token."""
        user_id = verify_token(refresh_token, token_type="refresh")
        
        if not user_id:
            raise UnauthorizedError("Invalid refresh token")
        
        user = await self.user_repo.get(int(user_id))
        
        if not user or not user.is_active:
            raise UnauthorizedError("User not found or inactive")
        
        access_token = create_access_token(
            subject=user.id,
            extra_claims={"email": user.email},
        )
        new_refresh_token = create_refresh_token(subject=user.id)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
    
    async def get_current_user(self, token: str) -> User:
        """Get current user from access token."""
        user_id = verify_token(token, token_type="access")
        
        if not user_id:
            raise UnauthorizedError("Invalid access token")
        
        user = await self.user_repo.get(int(user_id))
        
        if not user:
            raise UnauthorizedError("User not found")
        
        if not user.is_active:
            raise UnauthorizedError("Account is deactivated")
        
        return user

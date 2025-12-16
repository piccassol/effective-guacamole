"""
FastAPI dependencies for injection.
"""
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_token
from app.db.session import get_session
from app.db.repositories.user import UserRepository
from app.models.user import User
from app.services.auth_service import AuthService


# Security scheme
security = HTTPBearer(auto_error=False)


# Type aliases for cleaner signatures
SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_user_repository(session: SessionDep) -> UserRepository:
    """Get user repository instance."""
    return UserRepository(session)


UserRepoDep = Annotated[UserRepository, Depends(get_user_repository)]


async def get_auth_service(user_repo: UserRepoDep) -> AuthService:
    """Get auth service instance."""
    return AuthService(user_repo)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    user_repo: UserRepoDep,
) -> User:
    """
    Get the current authenticated user from the JWT token.
    
    Usage:
        @app.get("/protected")
        async def protected_route(user: User = Depends(get_current_user)):
            return {"user_id": user.id}
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = verify_token(credentials.credentials, token_type="access")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = await user_repo.get(int(user_id))
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def get_current_superuser(user: CurrentUserDep) -> User:
    """Get current user and verify they are a superuser."""
    if not user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superuser access required",
        )
    return user


SuperuserDep = Annotated[User, Depends(get_current_superuser)]


async def get_optional_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    user_repo: UserRepoDep,
) -> User | None:
    """
    Get the current user if authenticated, otherwise return None.
    Useful for routes that behave differently for authenticated users.
    """
    if not credentials:
        return None
    
    user_id = verify_token(credentials.credentials, token_type="access")
    
    if not user_id:
        return None
    
    user = await user_repo.get(int(user_id))
    
    if not user or not user.is_active:
        return None
    
    return user


OptionalUserDep = Annotated[User | None, Depends(get_optional_user)]


async def verify_api_key(
    x_api_key: Annotated[str | None, Header()] = None,
) -> str:
    """
    Verify API key from header.
    
    Usage:
        @app.get("/api-route")
        async def api_route(api_key: str = Depends(verify_api_key)):
            ...
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required",
        )
    
    # In production, verify against database
    # For now, just check it exists
    return x_api_key


APIKeyDep = Annotated[str, Depends(verify_api_key)]

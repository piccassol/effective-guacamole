"""
User management endpoints.
"""

from fastapi import APIRouter, HTTPException, Query, status

from app.api.v1.deps import DBDep, CurrentUser, CurrentSuperuser
from app.schemas.user import (
    UserResponse,
    UserPrivateResponse,
    UserListResponse,
    UserUpdate,
    UserPasswordUpdate,
)
from app.services.user import get_user_service


router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", response_model=UserListResponse)
async def list_users(
    db: DBDep,
    current_user: CurrentSuperuser,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    is_active: bool | None = None,
):
    """List all users (admin only)."""
    user_service = get_user_service(db)
    skip = (page - 1) * size
    
    users, total = await user_service.get_list(
        skip=skip,
        limit=size,
        is_active=is_active,
    )
    
    pages = (total + size - 1) // size
    
    return UserListResponse(
        items=users,
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


@router.get("/me", response_model=UserPrivateResponse)
async def get_current_user(current_user: CurrentUser):
    """Get current user profile with private info."""
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_current_user(
    data: UserUpdate,
    db: DBDep,
    current_user: CurrentUser,
):
    """Update current user profile."""
    user_service = get_user_service(db)
    updated = await user_service.update(current_user, data)
    return updated


@router.post("/me/password")
async def change_password(
    data: UserPasswordUpdate,
    db: DBDep,
    current_user: CurrentUser,
):
    """Change current user's password."""
    user_service = get_user_service(db)
    
    success = await user_service.update_password(
        current_user,
        data.current_password,
        data.new_password,
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    
    return {"message": "Password updated successfully"}


@router.post("/me/api-key")
async def generate_api_key(db: DBDep, current_user: CurrentUser):
    """Generate a new API key for current user."""
    user_service = get_user_service(db)
    api_key = await user_service.generate_api_key(current_user)
    return {"api_key": api_key}


@router.delete("/me/api-key")
async def revoke_api_key(db: DBDep, current_user: CurrentUser):
    """Revoke current user's API key."""
    user_service = get_user_service(db)
    await user_service.revoke_api_key(current_user)
    return {"message": "API key revoked"}


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: DBDep, current_user: CurrentSuperuser):
    """Get user by ID (admin only)."""
    user_service = get_user_service(db)
    user = await user_service.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, db: DBDep, current_user: CurrentSuperuser):
    """Delete user (admin only)."""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete yourself",
        )
    
    user_service = get_user_service(db)
    user = await user_service.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    await user_service.delete(user)

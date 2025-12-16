"""
User service layer for business logic.
"""

from typing import Optional, Sequence
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.core.security import hash_password, verify_password, generate_api_key


class UserService:
    """Service class for user operations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def get_by_api_key(self, api_key: str) -> Optional[User]:
        """Get user by API key."""
        result = await self.session.execute(
            select(User).where(User.api_key == api_key)
        )
        return result.scalar_one_or_none()
    
    async def get_list(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
    ) -> tuple[Sequence[User], int]:
        """Get paginated list of users."""
        query = select(User)
        count_query = select(func.count()).select_from(User)
        
        if is_active is not None:
            query = query.where(User.is_active == is_active)
            count_query = count_query.where(User.is_active == is_active)
        
        # Get total count
        total = await self.session.scalar(count_query) or 0
        
        # Get users
        result = await self.session.execute(
            query.offset(skip).limit(limit).order_by(User.created_at.desc())
        )
        users = result.scalars().all()
        
        return users, total
    
    async def create(self, data: UserCreate) -> User:
        """Create a new user."""
        user = User(
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user
    
    async def update(self, user: User, data: UserUpdate) -> User:
        """Update user profile."""
        update_data = data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(user, field, value)
        
        await self.session.flush()
        await self.session.refresh(user)
        return user
    
    async def update_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
    ) -> bool:
        """Update user password. Returns True if successful."""
        if not verify_password(current_password, user.hashed_password):
            return False
        
        user.hashed_password = hash_password(new_password)
        await self.session.flush()
        return True
    
    async def generate_api_key(self, user: User) -> str:
        """Generate a new API key for user."""
        api_key = generate_api_key()
        user.api_key = api_key
        await self.session.flush()
        return api_key
    
    async def revoke_api_key(self, user: User) -> None:
        """Revoke user's API key."""
        user.api_key = None
        await self.session.flush()
    
    async def authenticate(self, email: str, password: str) -> Optional[User]:
        """Authenticate user by email and password."""
        user = await self.get_by_email(email)
        
        if not user:
            return None
        
        if not verify_password(password, user.hashed_password):
            return None
        
        if not user.is_active:
            return None
        
        return user
    
    async def delete(self, user: User) -> None:
        """Delete a user."""
        await self.session.delete(user)
        await self.session.flush()


def get_user_service(session: AsyncSession) -> UserService:
    """Factory function for UserService."""
    return UserService(session)

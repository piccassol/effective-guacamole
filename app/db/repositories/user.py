"""
User repository with user-specific queries.
"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.base import BaseRepository
from app.models.user import User


class UserRepository(BaseRepository[User]):
    """Repository for User model."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, User)
    
    async def get_by_email(self, email: str) -> User | None:
        """Get a user by email address."""
        return await self.get_one_by(email=email)
    
    async def get_active_users(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[User]:
        """Get all active users."""
        stmt = (
            select(User)
            .where(User.is_active == True)
            .where(User.deleted_at.is_(None))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
    
    async def email_exists(self, email: str) -> bool:
        """Check if an email is already registered."""
        return await self.exists(email=email)
    
    async def verify_user(self, user_id: int) -> User | None:
        """Mark a user as verified."""
        return await self.update(user_id, {"is_verified": True})
    
    async def deactivate_user(self, user_id: int) -> User | None:
        """Deactivate a user account."""
        return await self.update(user_id, {"is_active": False})

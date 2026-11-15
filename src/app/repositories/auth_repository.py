from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_model import User


class AuthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        statement = select(User).where(func.lower(User.email) == normalized)
        return (await self.session.scalars(statement)).one_or_none()

    async def list_users(self, *, limit: int = 100, offset: int = 0) -> list[User]:
        statement = (
            select(User)
            .order_by(User.created_at.desc(), User.email.asc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self.session.scalars(statement)).all())

    async def create_user(
        self,
        *,
        email: str,
        display_name: str,
        password_hash: str,
        global_role: str = "user",
    ) -> User:
        user = User(
            email=email.strip().lower(),
            display_name=display_name.strip(),
            password_hash=password_hash,
            global_role=global_role,
            is_active=True,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update_user_password(self, user_id: UUID, password_hash: str) -> User | None:
        user = await self.session.get(User, user_id)
        if user is None:
            return None
        user.password_hash = password_hash
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update_user_role_and_status(
        self,
        user_id: UUID,
        *,
        global_role: str,
        is_active: bool | None = None,
    ) -> User | None:
        user = await self.session.get(User, user_id)
        if user is None:
            return None
        user.global_role = global_role
        if is_active is not None:
            user.is_active = is_active
        await self.session.flush()
        await self.session.refresh(user)
        return user

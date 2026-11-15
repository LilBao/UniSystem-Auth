from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import AuthenticatedUser, GlobalRole, Permission
from app.core.config import get_settings
from app.core.database import get_session
from app.core.error_codes import ErrorCode
from app.core.exceptions import AppError
from app.repositories.auth_repository import AuthRepository
from app.services.auth_service import AuthService

bearer_scheme = HTTPBearer(auto_error=False, scheme_name="BearerAuth")


def get_auth_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthService:
    settings = get_settings()
    return AuthService(AuthRepository(session), settings)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthenticatedUser:
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials.strip()
    ):
        raise AppError(ErrorCode.UNAUTHORIZED)
    return await auth_service.authenticate_access_token(credentials.credentials.strip())


def require_global_roles(
    *roles: GlobalRole,
) -> Callable[..., Awaitable[AuthenticatedUser]]:
    async def _dependency(
        current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        if not current_user.has_any_global_role(*roles):
            allowed_str = ", ".join(r.value for r in roles)
            raise AppError(
                ErrorCode.FORBIDDEN,
                f"Requires global role in [{allowed_str}]",
            )
        return current_user

    return _dependency


def require_permissions(
    *permissions: Permission,
) -> Callable[..., Awaitable[AuthenticatedUser]]:
    async def _dependency(
        current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        for perm in permissions:
            if not current_user.has_permission(perm):
                raise AppError(
                    ErrorCode.FORBIDDEN,
                    f"Missing required permission: {perm.value}",
                )
        return current_user

    return _dependency

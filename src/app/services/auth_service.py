from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.authorization import (
    COURSE_ROLE_PERMISSIONS,
    GLOBAL_ROLE_PERMISSIONS,
    GROUP_ROLE_PERMISSIONS,
    AuthenticatedUser,
    GlobalRole,
    Permission,
    TokenType,
    create_access_token,
    create_refresh_token,
    decode_token,
    evaluate_permission,
    hash_password,
    resolve_effective_permissions,
    verify_password,
)
from app.core.config import Settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import AppError
from app.models.user_model import User
from app.repositories.auth_repository import AuthRepository
from app.schemas.auth_schema import (
    AuthTokenResponse,
    ChangePasswordRequest,
    LoginRequest,
    PermissionCheckRequest,
    PermissionCheckResponse,
    PermissionMatrixResponse,
    RefreshTokenRequest,
    RegisterRequest,
    UpdateGlobalRoleRequest,
    UserResponse,
    VerifyTokenRequest,
    VerifyTokenResponse,
)


class AuthService:
    def __init__(self, repository: AuthRepository, settings: Settings) -> None:
        self.repository = repository
        self.settings = settings

    async def register(self, data: RegisterRequest) -> AuthTokenResponse:
        existing = await self.repository.get_user_by_email(data.email)
        if existing is not None:
            raise AppError(ErrorCode.DUPLICATE_RESOURCE, "Email already registered")

        password_hash = hash_password(
            data.password,
            rounds=self.settings.password_bcrypt_rounds,
        )
        try:
            user = await self.repository.create_user(
                email=data.email,
                display_name=data.display_name,
                password_hash=password_hash,
                global_role=GlobalRole.USER.value,
            )
        except IntegrityError as exc:
            raise AppError(ErrorCode.DUPLICATE_RESOURCE, "Email already registered") from exc

        return self._issue_tokens_for_user(user)

    async def login(self, data: LoginRequest) -> AuthTokenResponse:
        user = await self.repository.get_user_by_email(data.email)
        if user is None or not verify_password(data.password, user.password_hash):
            raise AppError(ErrorCode.UNAUTHORIZED, "Invalid email or password")

        if not user.is_active:
            raise AppError(ErrorCode.FORBIDDEN, "User account is deactivated")

        return self._issue_tokens_for_user(user)

    async def refresh_tokens(self, data: RefreshTokenRequest) -> AuthTokenResponse:
        claims = decode_token(
            data.refresh_token,
            self.settings,
            expected_type=TokenType.REFRESH,
        )
        user = await self.repository.get_user_by_id(claims.sub)
        if user is None:
            raise AppError(ErrorCode.UNAUTHORIZED, "User not found")
        if not user.is_active:
            raise AppError(ErrorCode.FORBIDDEN, "User account is deactivated")

        return self._issue_tokens_for_user(user)

    async def authenticate_access_token(self, token: str) -> AuthenticatedUser:
        claims = decode_token(
            token,
            self.settings,
            expected_type=TokenType.ACCESS,
        )
        user = await self.repository.get_user_by_id(claims.sub)
        if user is None:
            raise AppError(ErrorCode.UNAUTHORIZED, "User not found")
        if not user.is_active:
            raise AppError(ErrorCode.FORBIDDEN, "User account is deactivated")

        global_role = self._parse_global_role(user.global_role)
        permissions = resolve_effective_permissions(global_role)
        return AuthenticatedUser(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            global_role=global_role,
            is_active=user.is_active,
            permissions=permissions,
            token_jti=claims.jti,
        )

    async def verify_token(self, data: VerifyTokenRequest) -> VerifyTokenResponse:
        auth_user = await self.authenticate_access_token(data.access_token)
        user = await self.repository.get_user_by_id(auth_user.id)
        if user is None:
            raise AppError(ErrorCode.UNAUTHORIZED, "User not found")
        return VerifyTokenResponse(
            valid=True,
            token_jti=auth_user.token_jti,
            user=self._to_user_response(user),
        )

    async def get_profile(self, current_user: AuthenticatedUser) -> UserResponse:
        user = await self.repository.get_user_by_id(current_user.id)
        if user is None:
            raise AppError(ErrorCode.NOT_FOUND, "User not found")
        return self._to_user_response(user)

    async def get_user_by_id(self, user_id: UUID) -> UserResponse:
        user = await self.repository.get_user_by_id(user_id)
        if user is None:
            raise AppError(ErrorCode.NOT_FOUND, "User not found")
        return self._to_user_response(user)

    async def list_users(
        self,
        actor: AuthenticatedUser,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[UserResponse]:
        await self.enforce_permission(actor, Permission.USER_MANAGE)
        users = await self.repository.list_users(limit=limit, offset=offset)
        return [self._to_user_response(u) for u in users]

    async def change_password(
        self,
        current_user: AuthenticatedUser,
        data: ChangePasswordRequest,
    ) -> UserResponse:
        user = await self.repository.get_user_by_id(current_user.id)
        if user is None:
            raise AppError(ErrorCode.NOT_FOUND, "User not found")

        if not verify_password(data.current_password, user.password_hash):
            raise AppError(ErrorCode.UNAUTHORIZED, "Current password is incorrect")

        if data.current_password == data.new_password:
            raise AppError(
                ErrorCode.BAD_REQUEST,
                "New password must be different from current password",
            )

        new_hash = hash_password(
            data.new_password,
            rounds=self.settings.password_bcrypt_rounds,
        )
        updated = await self.repository.update_user_password(user.id, new_hash)
        if updated is None:
            raise AppError(ErrorCode.NOT_FOUND, "User not found")

        return self._to_user_response(updated)

    async def check_permission(
        self,
        actor: AuthenticatedUser,
        request: PermissionCheckRequest,
    ) -> PermissionCheckResponse:
        decision = evaluate_permission(
            request.permission,
            global_role=actor.global_role,
            course_role=request.course_role,
            group_role=request.group_role,
            is_course_creator=request.is_course_creator,
            require_course_membership=request.require_course_membership,
            require_group_membership_for_student=request.require_group_membership_for_student,
        )

        return PermissionCheckResponse(
            allowed=decision.allowed,
            permission=decision.permission,
            reason=decision.reason,
            matched_roles=list(decision.matched_roles),
            effective_permissions=sorted(
                decision.effective_permissions,
                key=lambda p: p.value,
            ),
        )

    async def enforce_permission(
        self,
        actor: AuthenticatedUser,
        permission: Permission,
    ) -> PermissionCheckResponse:
        result = await self.check_permission(
            actor,
            PermissionCheckRequest(permission=permission),
        )
        if not result.allowed:
            raise AppError(
                ErrorCode.FORBIDDEN,
                f"Permission '{permission.value}' denied ({result.reason})",
            )
        return result

    async def update_global_role(
        self,
        actor: AuthenticatedUser,
        target_user_id: UUID,
        data: UpdateGlobalRoleRequest,
    ) -> UserResponse:
        await self.enforce_permission(actor, Permission.USER_MANAGE)

        if actor.id == target_user_id and (
            data.global_role != GlobalRole.ADMIN or data.is_active is False
        ):
            raise AppError(
                ErrorCode.BAD_REQUEST,
                "Administrators cannot demote or deactivate their own account",
            )

        updated = await self.repository.update_user_role_and_status(
            target_user_id,
            global_role=data.global_role.value,
            is_active=data.is_active,
        )
        if updated is None:
            raise AppError(ErrorCode.NOT_FOUND, "Target user not found")

        return self._to_user_response(updated)

    @staticmethod
    def get_permission_matrix() -> PermissionMatrixResponse:
        return PermissionMatrixResponse(
            global_roles={
                role.value: sorted(perms, key=lambda p: p.value)
                for role, perms in GLOBAL_ROLE_PERMISSIONS.items()
            },
            course_roles={
                role.value: sorted(perms, key=lambda p: p.value)
                for role, perms in COURSE_ROLE_PERMISSIONS.items()
            },
            group_roles={
                role.value: sorted(perms, key=lambda p: p.value)
                for role, perms in GROUP_ROLE_PERMISSIONS.items()
            },
        )

    def _issue_tokens_for_user(self, user: User) -> AuthTokenResponse:
        global_role = self._parse_global_role(user.global_role)
        permissions = resolve_effective_permissions(global_role)
        access_token, expires_in = create_access_token(
            user_id=user.id,
            email=user.email,
            display_name=user.display_name,
            global_role=global_role,
            settings=self.settings,
            permissions=permissions,
        )
        refresh_token, refresh_expires_in = create_refresh_token(
            user_id=user.id,
            email=user.email,
            display_name=user.display_name,
            global_role=global_role,
            settings=self.settings,
        )
        return AuthTokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expires_in,
            refresh_expires_in=refresh_expires_in,
            user=self._to_user_response(user),
        )

    def _to_user_response(self, user: User) -> UserResponse:
        global_role = self._parse_global_role(user.global_role)
        permissions = sorted(
            resolve_effective_permissions(global_role),
            key=lambda p: p.value,
        )
        return UserResponse(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            global_role=global_role,
            is_active=user.is_active,
            permissions=permissions,
            created_at=getattr(user, "created_at", None),
        )

    @staticmethod
    def _parse_global_role(value: str) -> GlobalRole:
        try:
            return GlobalRole(value)
        except ValueError:
            return GlobalRole.USER

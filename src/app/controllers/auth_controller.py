from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.authorization import AuthenticatedUser
from app.dependencies import get_auth_service, get_current_user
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
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & Authorization"])


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    body: RegisterRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthTokenResponse:
    """Đăng ký tài khoản mới và cấp cặp JWT (access_token + refresh_token)."""
    return await service.register(body)


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    body: LoginRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthTokenResponse:
    """Đăng nhập bằng email/password và nhận cặp JWT."""
    return await service.login(body)


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh_token(
    body: RefreshTokenRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthTokenResponse:
    """Làm mới access_token và refresh_token từ refresh_token hợp lệ."""
    return await service.refresh_tokens(body)


@router.post("/verify", response_model=VerifyTokenResponse)
async def verify_access_token(
    body: VerifyTokenRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> VerifyTokenResponse:
    """Xác thực access_token và trả về thông tin user (dành cho các microservice khác)."""
    return await service.verify_token(body)


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    """Lấy thông tin tài khoản hiện tại cùng danh sách quyền hạn."""
    return await service.get_profile(current_user)


@router.post("/change-password", response_model=UserResponse)
async def change_password(
    body: ChangePasswordRequest,
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    """Đổi mật khẩu cho tài khoản đang đăng nhập."""
    return await service.change_password(current_user, body)


@router.get("/permissions/matrix", response_model=PermissionMatrixResponse)
async def get_permission_matrix(
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> PermissionMatrixResponse:
    """Trả về ma trận phân quyền chi tiết (RBAC) theo Global Role, Course Role và Group Role."""
    return service.get_permission_matrix()


@router.post("/permissions/check", response_model=PermissionCheckResponse)
async def check_permission(
    body: PermissionCheckRequest,
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> PermissionCheckResponse:
    """Kiểm tra quyền chi tiết của user hiện tại."""
    return await service.check_permission(current_user, body)


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[UserResponse]:
    """Liệt kê danh sách tài khoản người dùng (dành cho Admin)."""
    return await service.list_users(current_user, limit=limit, offset=offset)


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: UUID,
    _current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    """Lấy thông tin tài khoản theo user_id."""
    return await service.get_user_by_id(user_id)


@router.patch("/users/{user_id}/role", response_model=UserResponse)
async def update_user_global_role(
    user_id: UUID,
    body: UpdateGlobalRoleRequest,
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    """Cập nhật vai trò toàn cục hoặc trạng thái hoạt động (chỉ dành cho Admin)."""
    return await service.update_global_role(current_user, user_id, body)

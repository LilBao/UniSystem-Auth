from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.authorization import (
    CourseRole,
    GlobalRole,
    GroupRole,
    Permission,
    TokenType,
    create_access_token,
    decode_token,
    evaluate_permission,
    hash_password,
    verify_password,
)
from app.core.config import Settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import AppError
from app.dependencies import get_auth_service
from app.main import app
from app.models.user_model import User
from app.services.auth_service import AuthService


class FakeAuthRepository:
    def __init__(self) -> None:
        self.users_by_id: dict[UUID, User] = {}

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        return self.users_by_id.get(user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        for user in self.users_by_id.values():
            if user.email.lower() == normalized:
                return user
        return None

    async def list_users(self, *, limit: int = 100, offset: int = 0) -> list[User]:
        users = list(self.users_by_id.values())
        return users[offset : offset + limit]

    async def create_user(
        self,
        *,
        email: str,
        display_name: str,
        password_hash: str,
        global_role: str = "user",
    ) -> User:
        now = datetime.now(UTC)
        user = User(
            id=uuid4(),
            email=email.strip().lower(),
            display_name=display_name.strip(),
            password_hash=password_hash,
            global_role=global_role,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        self.users_by_id[user.id] = user
        return user

    async def update_user_password(self, user_id: UUID, password_hash: str) -> User | None:
        user = self.users_by_id.get(user_id)
        if user is None:
            return None
        user.password_hash = password_hash
        user.updated_at = datetime.now(UTC)
        return user

    async def update_user_role_and_status(
        self,
        user_id: UUID,
        *,
        global_role: str,
        is_active: bool | None = None,
    ) -> User | None:
        user = self.users_by_id.get(user_id)
        if user is None:
            return None
        user.global_role = global_role
        if is_active is not None:
            user.is_active = is_active
        user.updated_at = datetime.now(UTC)
        return user


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret_key="test-secret-key-with-at-least-32-characters",
        jwt_algorithm="HS256",
        jwt_access_token_expire_minutes=30,
        jwt_refresh_token_expire_days=7,
        jwt_issuer="unisystem-api",
        password_bcrypt_rounds=4,
    )


@pytest.fixture
def fake_repo(test_settings: Settings) -> FakeAuthRepository:
    repo = FakeAuthRepository()
    admin_id = UUID("00000000-0000-4000-8000-000000000010")
    now = datetime.now(UTC)
    repo.users_by_id[admin_id] = User(
        id=admin_id,
        email="admin@example.test",
        display_name="System Admin",
        password_hash=hash_password("Password123!", rounds=test_settings.password_bcrypt_rounds),
        global_role=GlobalRole.ADMIN.value,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    return repo


@pytest.fixture
def auth_service(fake_repo: FakeAuthRepository, test_settings: Settings) -> AuthService:
    return AuthService(fake_repo, test_settings)  # type: ignore[arg-type]


def test_password_hashing_and_jwt_roundtrip(test_settings: Settings) -> None:
    hashed = hash_password("SecurePass123", rounds=4)
    assert verify_password("SecurePass123", hashed)
    assert not verify_password("WrongPass123", hashed)

    uid = uuid4()
    token, expires_in = create_access_token(
        user_id=uid,
        email="user@example.test",
        display_name="Test User",
        global_role=GlobalRole.STUDENT,
        settings=test_settings,
    )
    assert expires_in == 1800

    claims = decode_token(token, test_settings, expected_type=TokenType.ACCESS)
    assert claims.sub == uid
    assert claims.email == "user@example.test"
    assert claims.global_role == GlobalRole.STUDENT
    assert Permission.USER_READ in claims.permissions


def test_rbac_permission_evaluation() -> None:
    decision_admin = evaluate_permission(
        Permission.USER_MANAGE,
        global_role=GlobalRole.ADMIN,
    )
    assert decision_admin.allowed
    assert decision_admin.reason == "GLOBAL_ADMIN"

    decision_student_submit = evaluate_permission(
        Permission.SUBMISSION_SUBMIT,
        global_role=GlobalRole.STUDENT,
        course_role=CourseRole.STUDENT,
        group_role=GroupRole.MEMBER,
        require_course_membership=True,
        require_group_membership_for_student=True,
    )
    assert decision_student_submit.allowed
    assert decision_student_submit.reason == "GROUP_ROLE:MEMBER"

    decision_no_group = evaluate_permission(
        Permission.SUBMISSION_SUBMIT,
        global_role=GlobalRole.STUDENT,
        course_role=CourseRole.STUDENT,
        group_role=None,
        require_course_membership=True,
        require_group_membership_for_student=True,
    )
    assert not decision_no_group.allowed
    assert decision_no_group.reason == "NOT_GROUP_MEMBER"


@pytest.mark.asyncio
async def test_register_login_verify_refresh_and_role_update(auth_service: AuthService) -> None:
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Register new user
            reg_res = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "Student1@Example.test",
                    "display_name": "Student One",
                    "password": "Password123!",
                },
            )
            assert reg_res.status_code == 201
            reg_data = reg_res.json()
            assert reg_data["user"]["email"] == "student1@example.test"
            access_token = reg_data["access_token"]
            refresh_token = reg_data["refresh_token"]
            student_id = reg_data["user"]["id"]

            # 2. Duplicate registration fails with 409
            dup_res = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "student1@example.test",
                    "display_name": "Duplicate",
                    "password": "Password123!",
                },
            )
            assert dup_res.status_code == 409

            # 3. Get profile (/me)
            me_res = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            assert me_res.status_code == 200
            assert me_res.json()["id"] == student_id

            # 4. Verify token endpoint (/verify)
            verify_res = await client.post(
                "/api/v1/auth/verify",
                json={"access_token": access_token},
            )
            assert verify_res.status_code == 200
            assert verify_res.json()["valid"] is True
            assert verify_res.json()["user"]["id"] == student_id

            # 5. Refresh tokens
            ref_res = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": refresh_token},
            )
            assert ref_res.status_code == 200
            assert "access_token" in ref_res.json()

            # 6. Admin login and role update
            admin_login = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "admin@example.test",
                    "password": "Password123!",
                },
            )
            assert admin_login.status_code == 200
            admin_token = admin_login.json()["access_token"]

            patch_res = await client.patch(
                f"/api/v1/auth/users/{student_id}/role",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={"global_role": "instructor", "is_active": True},
            )
            assert patch_res.status_code == 200
            assert patch_res.json()["global_role"] == "instructor"
            assert "course:create" in patch_res.json()["permissions"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_login_scenarios_success_wrong_password_deactivated_and_change_password(
    auth_service: AuthService,
) -> None:
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Đăng ký tài khoản để test login
            reg_res = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "login-user@example.test",
                    "display_name": "Login Tester",
                    "password": "Password123!",
                },
            )
            assert reg_res.status_code == 201
            user_id = reg_res.json()["user"]["id"]

            # 2. Đăng nhập thành công (kể cả viết hoa/khoảng trắng ở email)
            login_ok = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "  LOGIN-USER@Example.test ",
                    "password": "Password123!",
                },
            )
            assert login_ok.status_code == 200
            login_payload = login_ok.json()
            assert login_payload["token_type"] == "bearer"
            assert login_payload["user"]["email"] == "login-user@example.test"
            assert login_payload["access_token"]
            assert login_payload["refresh_token"]

            # 3. Đăng nhập sai mật khẩu -> 401 Unauthorized
            login_wrong_pw = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "login-user@example.test",
                    "password": "WrongPassword999!",
                },
            )
            assert login_wrong_pw.status_code == 401
            assert login_wrong_pw.json()["code"] == "unauthorized"

            # 4. Đăng nhập email không tồn tại -> 401 Unauthorized
            login_missing = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "nobody@example.test",
                    "password": "Password123!",
                },
            )
            assert login_missing.status_code == 401
            assert login_missing.json()["code"] == "unauthorized"

            # 5. Đổi mật khẩu và đăng nhập lại bằng mật khẩu mới
            user_token = login_payload["access_token"]
            change_pw_res = await client.post(
                "/api/v1/auth/change-password",
                headers={"Authorization": f"Bearer {user_token}"},
                json={
                    "current_password": "Password123!",
                    "new_password": "NewPassword456!",
                },
            )
            assert change_pw_res.status_code == 200

            old_pw_login = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "login-user@example.test",
                    "password": "Password123!",
                },
            )
            assert old_pw_login.status_code == 401

            new_pw_login = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "login-user@example.test",
                    "password": "NewPassword456!",
                },
            )
            assert new_pw_login.status_code == 200

            # 6. Admin khóa tài khoản (is_active=False) -> Đăng nhập bị từ chối 403 Forbidden
            admin_login = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "admin@example.test",
                    "password": "Password123!",
                },
            )
            admin_token = admin_login.json()["access_token"]

            deactivate_res = await client.patch(
                f"/api/v1/auth/users/{user_id}/role",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={"global_role": "student", "is_active": False},
            )
            assert deactivate_res.status_code == 200

            deactivated_login = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": "login-user@example.test",
                    "password": "NewPassword456!",
                },
            )
            assert deactivated_login.status_code == 403
            assert deactivated_login.json()["code"] == "forbidden"
    finally:
        app.dependency_overrides.clear()


def test_reject_refresh_token_as_access_token(test_settings: Settings) -> None:
    from app.core.authorization import create_refresh_token

    refresh_tok, _ = create_refresh_token(
        user_id=uuid4(),
        email="u@example.test",
        display_name="U",
        global_role=GlobalRole.USER,
        settings=test_settings,
    )
    with pytest.raises(AppError) as exc_info:
        decode_token(refresh_tok, test_settings, expected_type=TokenType.ACCESS)
    assert exc_info.value.code == ErrorCode.UNAUTHORIZED


@pytest.mark.asyncio
async def test_validation_error_and_health_and_permissions_endpoints(
    auth_service: AuthService,
) -> None:
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            health_res = await client.get("/health")
            assert health_res.status_code == 200
            assert health_res.json() == {"status": "ok", "service": "auth"}

            # Invalid email + weak password triggers Pydantic ValueError inside exc.errors()
            bad_reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "not-an-email",
                    "display_name": "Bad User",
                    "password": "short",
                },
            )
            assert bad_reg.status_code == 422
            assert bad_reg.json()["code"] == "validation_error"
            assert isinstance(bad_reg.json()["details"], list)

            matrix_res = await client.get("/api/v1/auth/permissions/matrix")
            assert matrix_res.status_code == 200
            matrix_data = matrix_res.json()
            assert "admin" in matrix_data["global_roles"]
            assert "instructor" in matrix_data["course_roles"]
            assert "leader" in matrix_data["group_roles"]
    finally:
        app.dependency_overrides.clear()

# ruff: noqa: E501
import asyncio
import logging
from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

logger = logging.getLogger("uvicorn.error")

engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)

_SCHEMA_MIGRATION_STATEMENTS: tuple[str, ...] = (
    """
    CREATE EXTENSION IF NOT EXISTS pgcrypto
    """,
    """
    CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
    BEGIN
      NEW.updated_at = now();
      RETURN NEW;
    END;
    $$ LANGUAGE plpgsql
    """,
    """
    CREATE TABLE IF NOT EXISTS users (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      email text NOT NULL UNIQUE,
      display_name text NOT NULL,
      password_hash text NOT NULL,
      global_role text NOT NULL DEFAULT 'user' CONSTRAINT ck_users_global_role CHECK (
        global_role IN ('user', 'student', 'instructor', 'admin')
      ),
      is_active boolean NOT NULL DEFAULT true,
      created_at timestamptz NOT NULL DEFAULT now(),
      updated_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    ALTER TABLE users
    ADD COLUMN IF NOT EXISTS password_hash text
    """,
    """
    ALTER TABLE users
    DROP CONSTRAINT IF EXISTS users_global_role_check,
    DROP CONSTRAINT IF EXISTS ck_users_global_role
    """,
    """
    ALTER TABLE users
    ADD CONSTRAINT ck_users_global_role
    CHECK (global_role IN ('user', 'student', 'instructor', 'admin'))
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS uq_users_normalized_email
    ON users (lower(email))
    """,
    """
    DROP TRIGGER IF EXISTS users_updated_at ON users
    """,
    """
    CREATE TRIGGER users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at()
    """,
)

_SEED_PASSWORD_HASH = "$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh."

_LOCAL_SEED_STATEMENTS: tuple[str, ...] = (
    f"""
    INSERT INTO users (id, email, display_name, password_hash, global_role, is_active)
    VALUES
        ('00000000-0000-4000-8000-000000000010', 'admin@example.test', 'System Administrator', '{_SEED_PASSWORD_HASH}', 'admin', true),
        ('00000000-0000-4000-8000-000000000101', 'gv1@hcmut.edu.vn', 'TS. Nguyễn Hoàng Nam', '{_SEED_PASSWORD_HASH}', 'instructor', true),
        ('00000000-0000-4000-8000-000000000102', 'gv2@hcmut.edu.vn', 'PGS.TS. Trần Minh Khoa', '{_SEED_PASSWORD_HASH}', 'instructor', true),
        ('00000000-0000-4000-8000-000000000103', 'gv3@hcmut.edu.vn', 'TS. Lê Thị Thu Hà', '{_SEED_PASSWORD_HASH}', 'instructor', true),
        ('00000000-0000-4000-8000-000000000104', 'gv4@hcmut.edu.vn', 'ThS. Phạm Đức Anh', '{_SEED_PASSWORD_HASH}', 'instructor', true),
        ('00000000-0000-4000-8000-000000000105', 'gv5@hcmut.edu.vn', 'TS. Võ Quốc Bảo', '{_SEED_PASSWORD_HASH}', 'instructor', true),
        ('00000000-0000-4000-8000-000000000201', 'sv01@hcmut.edu.vn', 'Nguyễn Minh Anh', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000202', 'sv02@hcmut.edu.vn', 'Trần Quốc Huy', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000203', 'sv03@hcmut.edu.vn', 'Lê Ngọc Linh', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000204', 'sv04@hcmut.edu.vn', 'Phạm Gia Bảo', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000205', 'sv05@hcmut.edu.vn', 'Huỳnh Tấn Phát', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000206', 'sv06@hcmut.edu.vn', 'Võ Thảo Nguyên', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000207', 'sv07@hcmut.edu.vn', 'Đặng Quang Vinh', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000208', 'sv08@hcmut.edu.vn', 'Bùi Khánh Vy', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000209', 'sv09@hcmut.edu.vn', 'Đỗ Hoàng Long', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000210', 'sv10@hcmut.edu.vn', 'Ngô Thanh Tùng', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000211', 'sv11@hcmut.edu.vn', 'Dương Mỹ Duyên', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000212', 'sv12@hcmut.edu.vn', 'Lý Trung Kiên', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000213', 'sv13@hcmut.edu.vn', 'Phan Nhật Minh', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000214', 'sv14@hcmut.edu.vn', 'Trương Hải Yến', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000215', 'sv15@hcmut.edu.vn', 'Vũ Tuấn Kiệt', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000216', 'sv16@hcmut.edu.vn', 'Mai Phương Thảo', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000217', 'sv17@hcmut.edu.vn', 'Hồ Văn Thịnh', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000218', 'sv18@hcmut.edu.vn', 'Nguyễn Thị Kim Ngân', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000219', 'sv19@hcmut.edu.vn', 'Tạ Duy Khang', '{_SEED_PASSWORD_HASH}', 'student', true),
        ('00000000-0000-4000-8000-000000000220', 'sv20@hcmut.edu.vn', 'Cao Bảo Trâm', '{_SEED_PASSWORD_HASH}', 'student', true)
    ON CONFLICT (id) DO UPDATE
    SET
        email = EXCLUDED.email,
        display_name = EXCLUDED.display_name,
        password_hash = COALESCE(users.password_hash, EXCLUDED.password_hash),
        global_role = EXCLUDED.global_role,
        is_active = true
    """,
)


async def _ensure_database_exists(database_url: str) -> None:
    url = make_url(database_url)
    target_db = url.database
    if not target_db or not target_db.replace("_", "").replace("-", "").isalnum():
        return
    admin_url = url.set(database="postgres")
    admin_engine = create_async_engine(
        admin_url,
        isolation_level="AUTOCOMMIT",
        connect_args={"timeout": 3},
    )
    try:
        async with admin_engine.connect() as conn:
            exists = await conn.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :db_name"),
                {"db_name": target_db},
            )
            if not exists:
                await conn.execute(text(f'CREATE DATABASE "{target_db}"'))
                logger.info("Created dedicated auth database: %s", target_db)
    finally:
        await admin_engine.dispose()


async def _apply_schema_migrations(settings_app_env: str, database_url: str) -> None:
    if settings_app_env == "local":
        try:
            await _ensure_database_exists(database_url)
        except Exception as db_exc:
            logger.debug("Skipping automatic database creation: %s", db_exc)

    async with engine.begin() as conn:
        for statement in _SCHEMA_MIGRATION_STATEMENTS:
            await conn.execute(text(statement))

        if settings_app_env == "local":
            for statement in _LOCAL_SEED_STATEMENTS:
                await conn.execute(text(statement))


async def ensure_schema_migrations() -> None:
    """Apply idempotent auth schema migrations and local user seed data."""
    try:
        settings = get_settings()
        await asyncio.wait_for(
            _apply_schema_migrations(settings.app_env, settings.database_url),
            timeout=5.0,
        )
        logger.info("Auth database schema and local seed users verified.")
    except Exception as exc:
        logger.warning("Could not auto-apply auth database migrations on startup: %s", exc)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        async with session.begin():
            yield session

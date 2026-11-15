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
)

_LOCAL_SEED_STATEMENTS: tuple[str, ...] = (
    """
    INSERT INTO users (id, email, display_name, password_hash, global_role, is_active)
    VALUES
        (
            '00000000-0000-4000-8000-000000000001',
            'local-test@example.test',
            'Nguyễn Văn A (Student Leader)',
            '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
            'student',
            true
        ),
        (
            '00000000-0000-4000-8000-000000000010',
            'admin@example.test',
            'System Administrator',
            '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
            'admin',
            true
        ),
        (
            '00000000-0000-4000-8000-000000000011',
            'instructor@example.test',
            'TS. Trần Văn Giảng Viên',
            '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
            'instructor',
            true
        ),
        (
            '00000000-0000-4000-8000-000000000012',
            'ta@example.test',
            'Lê Thị Trợ Giảng (TA)',
            '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
            'user',
            true
        ),
        (
            '00000000-0000-4000-8000-000000000013',
            'student2@example.test',
            'Phạm Minh B (Student Member)',
            '$2b$12$R3oRLA8UNdVlYdHGDAwOiuznu56cLqUtBGhqAdVQZ9exgFketyCh.',
            'student',
            true
        )
    ON CONFLICT (id) DO UPDATE
    SET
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
    admin_engine = create_async_engine(admin_url, isolation_level="AUTOCOMMIT")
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


async def ensure_schema_migrations() -> None:
    """Apply idempotent auth schema migrations and local user seed data."""
    try:
        settings = get_settings()
        if settings.app_env == "local":
            try:
                await _ensure_database_exists(settings.database_url)
            except Exception as db_exc:
                logger.debug("Skipping automatic database creation: %s", db_exc)

        async with engine.begin() as conn:
            for statement in _SCHEMA_MIGRATION_STATEMENTS:
                await conn.execute(text(statement))

            if settings.app_env == "local":
                for statement in _LOCAL_SEED_STATEMENTS:
                    await conn.execute(text(statement))
        logger.info("Auth database schema and local seed users verified.")
    except Exception as exc:
        logger.warning("Could not auto-apply auth database migrations on startup: %s", exc)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        async with session.begin():
            yield session

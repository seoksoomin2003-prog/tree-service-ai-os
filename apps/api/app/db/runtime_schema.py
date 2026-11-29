import logging

from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.core.config import settings
from app.db import rls
from app.db.session import engine, migration_engine

logger = logging.getLogger("app.rls")


def ensure_runtime_schema() -> None:
    statements = [
        "ALTER TABLE tenants ADD COLUMN IF NOT EXISTS country VARCHAR",
        "ALTER TABLE tenants ADD COLUMN IF NOT EXISTS onboarding_complete BOOLEAN DEFAULT false",
        "UPDATE tenants SET onboarding_complete = false WHERE onboarding_complete IS NULL",
        "ALTER TABLE tenants ALTER COLUMN onboarding_complete SET DEFAULT false",
        "ALTER TABLE tenants ADD COLUMN IF NOT EXISTS locale VARCHAR DEFAULT 'en-US'",
        "ALTER TABLE tenants ADD COLUMN IF NOT EXISTS measurement_system VARCHAR DEFAULT 'Imperial'",
        "ALTER TABLE tenants ADD COLUMN IF NOT EXISTS time_format VARCHAR DEFAULT '12h'",
        "UPDATE tenants SET locale = 'en-US' WHERE locale IS NULL",
        "UPDATE tenants SET measurement_system = 'Imperial' WHERE measurement_system IS NULL",
        "UPDATE tenants SET time_format = '12h' WHERE time_format IS NULL",
        "ALTER TABLE jobs ADD COLUMN IF NOT EXISTS scheduled_at TIMESTAMP WITH TIME ZONE",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_login_attempts INTEGER DEFAULT 0",
        "UPDATE users SET failed_login_attempts = 0 WHERE failed_login_attempts IS NULL",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until TIMESTAMP WITH TIME ZONE",
        """
        CREATE TABLE IF NOT EXISTS password_histories (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            hashed_password VARCHAR NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        )
        """
    ]

    try:
        with migration_engine.begin() as connection:
            connection.execute(text("SELECT set_config('app.rls_bypass', 'on', true)"))
            for statement in statements:
                connection.execute(text(statement))
            rls.provision_app_role(connection, settings.DATABASE_URL)
            rls.apply_policies(connection)
    except ProgrammingError as exc:
        # The runtime role cannot change the schema, and should not be able to.
        # Without MIGRATION_DATABASE_URL the schema and policies come from migrations.
        message = str(exc).lower()
        not_owner = "permission denied" in message or "must be owner" in message
        if migration_engine is not engine or not not_owner:
            raise
        logger.warning("Skipping startup schema maintenance: the runtime role is not the schema owner.")

    if not rls.rls_enforced(engine):
        logger.error(
            "ROW-LEVEL SECURITY IS NOT ENFORCED: the role in DATABASE_URL is a superuser or has "
            "BYPASSRLS, or a table has no forced policy. Tenant isolation currently relies on "
            "application filters only. Point DATABASE_URL at a restricted role and set "
            "MIGRATION_DATABASE_URL to the owner role."
        )

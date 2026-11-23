from sqlalchemy import text

from app.db.session import engine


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
        """,
        "ALTER TABLE user_sessions ENABLE ROW LEVEL SECURITY",
        "DROP POLICY IF EXISTS user_session_tenant_isolation ON user_sessions",
        """
        CREATE POLICY user_session_tenant_isolation ON user_sessions
        FOR ALL USING (
            user_id IN (SELECT id FROM users WHERE tenant_id = get_current_tenant_id())
        )
        """,
        "ALTER TABLE password_histories ENABLE ROW LEVEL SECURITY",
        "DROP POLICY IF EXISTS password_history_tenant_isolation ON password_histories",
        """
        CREATE POLICY password_history_tenant_isolation ON password_histories
        FOR ALL USING (
            user_id IN (SELECT id FROM users WHERE tenant_id = get_current_tenant_id())
        )
        """
    ]

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))

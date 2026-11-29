"""enforce row level security on every table

Revision ID: f3a91c7e2b40
Revises: d8a4a2c76c0b
"""
import os

from alembic import op

from app.db import rls

revision = 'f3a91c7e2b40'
down_revision = 'd8a4a2c76c0b'
branch_labels = None
depends_on = None


def upgrade() -> None:
    connection = op.get_bind()
    app_url = os.getenv("DATABASE_URL")
    if app_url and os.getenv("MIGRATION_DATABASE_URL"):
        rls.provision_app_role(connection, app_url)
    rls.apply_policies(connection)


def downgrade() -> None:
    op.execute("""
    DO $$
    DECLARE t RECORD;
    BEGIN
        FOR t IN SELECT c.relname FROM pg_class c
                 WHERE c.relkind = 'r' AND c.relnamespace = 'public'::regnamespace
                   AND c.relname <> 'alembic_version'
        LOOP
            EXECUTE format('ALTER TABLE %I NO FORCE ROW LEVEL SECURITY', t.relname);
        END LOOP;
    END $$;
    """)

"""onboarding_auth_refinement

Revision ID: 7c8e3db54711
Revises: 0e59677e15b6
Create Date: 2026-06-28 15:20:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "7c8e3db54711"
down_revision = "0e59677e15b6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE tenants ADD COLUMN IF NOT EXISTS country VARCHAR")
    op.execute("ALTER TABLE tenants ADD COLUMN IF NOT EXISTS onboarding_complete BOOLEAN DEFAULT false")

    op.execute(
        """
        UPDATE tenants
        SET country = COALESCE(country, business_region, 'United States'),
            onboarding_complete = COALESCE(onboarding_complete, false),
            default_currency = COALESCE(default_currency, 'USD'),
            default_language = COALESCE(default_language, 'en'),
            timezone = COALESCE(timezone, 'America/New_York'),
            date_format = COALESCE(date_format, 'MM/DD/YYYY'),
            number_format = COALESCE(number_format, 'en-US')
        """
    )

    op.execute("ALTER TABLE tenants ALTER COLUMN onboarding_complete SET DEFAULT false")
    op.execute("UPDATE tenants SET onboarding_complete = false WHERE onboarding_complete IS NULL")
    op.execute("ALTER TABLE tenants ALTER COLUMN onboarding_complete SET NOT NULL")


def downgrade() -> None:
    op.execute("ALTER TABLE tenants DROP COLUMN IF EXISTS onboarding_complete")
    op.execute("ALTER TABLE tenants DROP COLUMN IF EXISTS country")

"""add_quote_snapshot_columns

Revision ID: d8a4a2c76c0b
Revises: cd4459793c6d
Create Date: 2026-07-24 18:56:12.492834

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd8a4a2c76c0b'
down_revision = 'cd4459793c6d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('quotes', sa.Column('base_currency', sa.String(length=10), nullable=True))
    op.add_column('quotes', sa.Column('display_currency', sa.String(length=10), nullable=True))
    op.add_column('quotes', sa.Column('exchange_rate_used', sa.Numeric(precision=15, scale=6), nullable=True))
    op.add_column('quotes', sa.Column('exchange_rate_timestamp', sa.DateTime(timezone=True), nullable=True))
    op.add_column('quotes', sa.Column('currency_snapshot', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('pricing_version', sa.String(length=50), nullable=True))
    op.add_column('quotes', sa.Column('prompt_version', sa.String(length=50), nullable=True))
    op.add_column('quotes', sa.Column('ai_confidence', sa.Numeric(precision=5, scale=4), nullable=True))
    op.add_column('quotes', sa.Column('requires_human_review', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('quotes', sa.Column('reviewed_by', sa.String(length=255), nullable=True))
    op.add_column('quotes', sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('quotes', sa.Column('is_approved', sa.Boolean(), server_default='true', nullable=False))
    op.add_column('quotes', sa.Column('gemini_output', sa.Text(), nullable=True))
    op.add_column('quotes', sa.Column('pricing_inputs', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('region_profile', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('risk_breakdown', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('feature_extraction', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('labor_breakdown', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('equipment_breakdown', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('travel_breakdown', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('insurance_breakdown', sa.JSON(), nullable=True))
    op.add_column('quotes', sa.Column('final_quote', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('quotes', 'final_quote')
    op.drop_column('quotes', 'insurance_breakdown')
    op.drop_column('quotes', 'travel_breakdown')
    op.drop_column('quotes', 'equipment_breakdown')
    op.drop_column('quotes', 'labor_breakdown')
    op.drop_column('quotes', 'feature_extraction')
    op.drop_column('quotes', 'risk_breakdown')
    op.drop_column('quotes', 'region_profile')
    op.drop_column('quotes', 'pricing_inputs')
    op.drop_column('quotes', 'gemini_output')
    op.drop_column('quotes', 'is_approved')
    op.drop_column('quotes', 'reviewed_at')
    op.drop_column('quotes', 'reviewed_by')
    op.drop_column('quotes', 'requires_human_review')
    op.drop_column('quotes', 'ai_confidence')
    op.drop_column('quotes', 'prompt_version')
    op.drop_column('quotes', 'pricing_version')
    op.drop_column('quotes', 'currency_snapshot')
    op.drop_column('quotes', 'exchange_rate_timestamp')
    op.drop_column('quotes', 'exchange_rate_used')
    op.drop_column('quotes', 'display_currency')
    op.drop_column('quotes', 'base_currency')

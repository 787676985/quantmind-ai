"""add ai tables

Revision ID: add_ai_tables
Revises: add_strategy_and_backtest_tables
Create Date: 2026-08-02 00:00:00

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'add_ai_tables'
down_revision = 'add_strategy_and_backtest_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'ai_channels',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('protocol', sa.String(length=30), nullable=False),
        sa.Column('base_url', sa.String(length=255), nullable=False),
        sa.Column('api_key', sa.String(length=500), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('auto_discovery', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'ai_models',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('channel_id', sa.Integer(), nullable=False),
        sa.Column('model_id', sa.String(length=100), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=True),
        sa.Column('capabilities', sa.JSON(), nullable=False),
        sa.Column('max_tokens', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_default', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['channel_id'], ['ai_channels.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('channel_id', 'model_id', name='uq_ai_models_channel_model')
    )

    op.create_table(
        'ai_analyses',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('analysis_type', sa.String(length=30), nullable=False),
        sa.Column('target', sa.String(length=50), nullable=False),
        sa.Column('analysis_date', sa.Date(), nullable=False),
        sa.Column('model_id', sa.String(length=100), nullable=False),
        sa.Column('channel_name', sa.String(length=50), nullable=False),
        sa.Column('content', sa.JSON(), nullable=False),
        sa.Column('tokens_used', sa.Integer(), nullable=False),
        sa.Column('latency_ms', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('analysis_type', 'target', 'analysis_date', name='uq_ai_analyses_type_target_date')
    )
    op.create_index(op.f('ix_ai_analyses_analysis_date'), 'ai_analyses', ['analysis_date'], unique=False)
    op.create_index(op.f('ix_ai_analyses_target'), 'ai_analyses', ['target'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_ai_analyses_target'), table_name='ai_analyses')
    op.drop_index(op.f('ix_ai_analyses_analysis_date'), table_name='ai_analyses')
    op.drop_table('ai_analyses')
    op.drop_table('ai_models')
    op.drop_table('ai_channels')


"""add stock tables

Revision ID: add_stock_tables
Revises: initial
Create Date: 2025-01-01 00:00:00

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'add_stock_tables'
down_revision = 'initial'
branch_labels = None
depends_on = None


def upgrade() -&gt; None:
    op.create_table(
        'stocks',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('ts_code', sa.String(length=20), nullable=False),
        sa.Column('symbol', sa.String(length=10), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('market', sa.String(length=10), nullable=False),
        sa.Column('industry', sa.String(length=50), nullable=True),
        sa.Column('list_date', sa.Date(), nullable=True),
        sa.Column('delist_date', sa.Date(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ts_code'),
    )
    op.create_index(op.f('ix_stocks_symbol'), 'stocks', ['symbol'], unique=False)
    op.create_index(op.f('ix_stocks_ts_code'), 'stocks', ['ts_code'], unique=False)

    op.create_table(
        'daily_quotes',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('ts_code', sa.String(length=20), nullable=False),
        sa.Column('trade_date', sa.Date(), nullable=False),
        sa.Column('open', sa.Float(), nullable=True),
        sa.Column('close', sa.Float(), nullable=True),
        sa.Column('high', sa.Float(), nullable=True),
        sa.Column('low', sa.Float(), nullable=True),
        sa.Column('pre_close', sa.Float(), nullable=True),
        sa.Column('change', sa.Float(), nullable=True),
        sa.Column('pct_chg', sa.Float(), nullable=True),
        sa.Column('vol', sa.Float(), nullable=True),
        sa.Column('amount', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ts_code', 'trade_date', name='uq_daily_quotes_ts_code_trade_date')
    )
    op.create_index(op.f('ix_daily_quotes_trade_date'), 'daily_quotes', ['trade_date'], unique=False)
    op.create_index(op.f('ix_daily_quotes_ts_code'), 'daily_quotes', ['ts_code'], unique=False)

    op.create_table(
        'fundamentals',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('ts_code', sa.String(length=20), nullable=False),
        sa.Column('trade_date', sa.Date(), nullable=False),
        sa.Column('pe', sa.Float(), nullable=True),
        sa.Column('pb', sa.Float(), nullable=True),
        sa.Column('total_mv', sa.Float(), nullable=True),
        sa.Column('circ_mv', sa.Float(), nullable=True),
        sa.Column('turnover_rate', sa.Float(), nullable=True),
        sa.Column('volume_ratio', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ts_code', 'trade_date', name='uq_fundamentals_ts_code_trade_date')
    )
    op.create_index(op.f('ix_fundamentals_trade_date'), 'fundamentals', ['trade_date'], unique=False)
    op.create_index(op.f('ix_fundamentals_ts_code'), 'fundamentals', ['ts_code'], unique=False)

    op.create_table(
        'money_flows',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('ts_code', sa.String(length=20), nullable=False),
        sa.Column('trade_date', sa.Date(), nullable=False),
        sa.Column('main_net_inflow', sa.Float(), nullable=True),
        sa.Column('main_net_inflow_pct', sa.Float(), nullable=True),
        sa.Column('super_large_net_inflow', sa.Float(), nullable=True),
        sa.Column('large_net_inflow', sa.Float(), nullable=True),
        sa.Column('medium_net_inflow', sa.Float(), nullable=True),
        sa.Column('small_net_inflow', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ts_code', 'trade_date', name='uq_money_flows_ts_code_trade_date')
    )
    op.create_index(op.f('ix_money_flows_trade_date'), 'money_flows', ['trade_date'], unique=False)
    op.create_index(op.f('ix_money_flows_ts_code'), 'money_flows', ['ts_code'], unique=False)


def downgrade() -&gt; None:
    op.drop_index(op.f('ix_money_flows_ts_code'), table_name='money_flows')
    op.drop_index(op.f('ix_money_flows_trade_date'), table_name='money_flows')
    op.drop_table('money_flows')

    op.drop_index(op.f('ix_fundamentals_ts_code'), table_name='fundamentals')
    op.drop_index(op.f('ix_fundamentals_trade_date'), table_name='fundamentals')
    op.drop_table('fundamentals')

    op.drop_index(op.f('ix_daily_quotes_ts_code'), table_name='daily_quotes')
    op.drop_index(op.f('ix_daily_quotes_trade_date'), table_name='daily_quotes')
    op.drop_table('daily_quotes')

    op.drop_index(op.f('ix_stocks_ts_code'), table_name='stocks')
    op.drop_index(op.f('ix_stocks_symbol'), table_name='stocks')
    op.drop_table('stocks')

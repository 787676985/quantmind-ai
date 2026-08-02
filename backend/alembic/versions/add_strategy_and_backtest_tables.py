"""add strategy and backtest tables

Revision ID: add_strategy_and_backtest_tables
Revises: add_stock_tables
Create Date: 2026-08-02 00:00:00

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'add_strategy_and_backtest_tables'
down_revision = 'add_stock_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'strategy_scores',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('ts_code', sa.String(length=20), nullable=False),
        sa.Column('trade_date', sa.Date(), nullable=False),
        sa.Column('total_score', sa.Float(), nullable=False),
        sa.Column('grade', sa.String(length=2), nullable=False),
        sa.Column('signal', sa.String(length=20), nullable=False),
        sa.Column('group_scores', sa.JSON(), nullable=False),
        sa.Column('strategy_details', sa.JSON(), nullable=False),
        sa.Column('recommend', sa.Text(), nullable=True),
        sa.Column('risk', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ts_code', 'trade_date', name='uq_strategy_scores_ts_code_trade_date')
    )
    op.create_index(op.f('ix_strategy_scores_trade_date'), 'strategy_scores', ['trade_date'], unique=False)
    op.create_index(op.f('ix_strategy_scores_ts_code'), 'strategy_scores', ['ts_code'], unique=False)

    op.create_table(
        'backtest_results',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('strategy_name', sa.String(length=50), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('initial_capital', sa.Float(), nullable=False),
        sa.Column('final_capital', sa.Float(), nullable=False),
        sa.Column('total_return', sa.Float(), nullable=False),
        sa.Column('annual_return', sa.Float(), nullable=False),
        sa.Column('max_drawdown', sa.Float(), nullable=False),
        sa.Column('win_rate', sa.Float(), nullable=False),
        sa.Column('total_trades', sa.Integer(), nullable=False),
        sa.Column('profit_trades', sa.Integer(), nullable=False),
        sa.Column('loss_trades', sa.Integer(), nullable=False),
        sa.Column('daily_returns', sa.JSON(), nullable=False),
        sa.Column('trade_records', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('backtest_results')
    op.drop_index(op.f('ix_strategy_scores_ts_code'), table_name='strategy_scores')
    op.drop_index(op.f('ix_strategy_scores_trade_date'), table_name='strategy_scores')
    op.drop_table('strategy_scores')

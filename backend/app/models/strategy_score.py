
from datetime import datetime, date, timezone
from sqlalchemy import String, Date, Float, DateTime, Index, Integer, UniqueConstraint, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class StrategyScore(Base):
    __tablename__ = "strategy_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), nullable=False)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    grade: Mapped[str] = mapped_column(String(2), nullable=False)
    signal: Mapped[str] = mapped_column(String(20), nullable=False)
    group_scores: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    strategy_details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    recommend: Mapped[str] = mapped_column(Text, nullable=True)
    risk: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        Index("ix_strategy_scores_ts_code", "ts_code"),
        Index("ix_strategy_scores_trade_date", "trade_date"),
        UniqueConstraint("ts_code", "trade_date", name="uq_strategy_scores_ts_code_trade_date"),
    )

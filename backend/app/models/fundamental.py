
from datetime import datetime, date, timezone
from sqlalchemy import String, Date, Float, DateTime, Index, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class Fundamental(Base):
    __tablename__ = "fundamentals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), nullable=False)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False)
    pe: Mapped[float] = mapped_column(Float, nullable=True)
    pb: Mapped[float] = mapped_column(Float, nullable=True)
    total_mv: Mapped[float] = mapped_column(Float, nullable=True)
    circ_mv: Mapped[float] = mapped_column(Float, nullable=True)
    turnover_rate: Mapped[float] = mapped_column(Float, nullable=True)
    volume_ratio: Mapped[float] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        Index("ix_fundamentals_ts_code", "ts_code"),
        Index("ix_fundamentals_trade_date", "trade_date"),
        UniqueConstraint("ts_code", "trade_date", name="uq_fundamentals_ts_code_trade_date"),
    )

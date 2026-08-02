
from datetime import datetime, date, timezone
from sqlalchemy import String, Date, Float, DateTime, Index, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class MoneyFlow(Base):
    __tablename__ = "money_flows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), nullable=False)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False)
    main_net_inflow: Mapped[float] = mapped_column(Float, nullable=True)
    main_net_inflow_pct: Mapped[float] = mapped_column(Float, nullable=True)
    super_large_net_inflow: Mapped[float] = mapped_column(Float, nullable=True)
    large_net_inflow: Mapped[float] = mapped_column(Float, nullable=True)
    medium_net_inflow: Mapped[float] = mapped_column(Float, nullable=True)
    small_net_inflow: Mapped[float] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        Index("ix_money_flows_ts_code", "ts_code"),
        Index("ix_money_flows_trade_date", "trade_date"),
        UniqueConstraint("ts_code", "trade_date", name="uq_money_flows_ts_code_trade_date"),
    )

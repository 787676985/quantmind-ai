
from datetime import datetime, date, timezone
from sqlalchemy import String, Date, Boolean, DateTime, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class Stock(Base):
    __tablename__ = "stocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    symbol: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    market: Mapped[str] = mapped_column(String(10), nullable=False)
    industry: Mapped[str] = mapped_column(String(50), nullable=True)
    list_date: Mapped[date] = mapped_column(Date, nullable=True)
    delist_date: Mapped[date] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )

    __table_args__ = (
        Index("ix_stocks_ts_code", "ts_code"),
        Index("ix_stocks_symbol", "symbol"),
    )

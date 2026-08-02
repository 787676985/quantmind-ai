
from datetime import datetime, date, timezone
from sqlalchemy import String, Date, DateTime, Integer, JSON, Text, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class AiAnalysis(Base):
    __tablename__ = "ai_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_type: Mapped[str] = mapped_column(String(30), nullable=False)
    target: Mapped[str] = mapped_column(String(50), nullable=False)
    analysis_date: Mapped[date] = mapped_column(Date, nullable=False)
    model_id: Mapped[str] = mapped_column(String(100), nullable=False)
    channel_name: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        Index("ix_ai_analyses_target", "target"),
        Index("ix_ai_analyses_analysis_date", "analysis_date"),
        UniqueConstraint("analysis_type", "target", "analysis_date", name="uq_ai_analyses_type_target_date"),
    )

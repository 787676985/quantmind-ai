
import json
from datetime import date, datetime
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.ai_analysis import AiAnalysis


def save_analysis(
    db: Session,
    analysis_type: str,
    target: str,
    analysis_date: date,
    model_id: str,
    channel_name: str,
    content: Dict[str, Any],
    tokens_used: int = 0,
    latency_ms: int = 0
) -> AiAnalysis:
    record = AiAnalysis(
        analysis_type=analysis_type,
        target=target,
        analysis_date=analysis_date,
        model_id=model_id,
        channel_name=channel_name,
        content=content,
        tokens_used=tokens_used,
        latency_ms=latency_ms,
    )
    db.merge(record)
    db.commit()
    db.refresh(record)
    app_logger.info(f"Saved AI analysis: {analysis_type}/{target}/{analysis_date}")
    return record


def format_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str, indent=2)


def today_str(fmt: str = "%Y-%m-%d") -> str:
    return datetime.now().strftime(fmt)

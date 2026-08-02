
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.ai_channel import AiChannel


def seed_ai_channels(db: Session = None) -> None:
    session = db or SessionLocal()
    try:
        existing = session.query(AiChannel).first()
        if existing:
            app_logger.info("AI channels already exist, skip seeding")
            return

        channel = AiChannel(
            name="AIHubmix",
            protocol="openai_compatible",
            base_url="https://aihubmix.com/v1",
            api_key="",
            description="AIHubmix 聚合平台，支持 OpenAI/DeepSeek/Gemini 等多模型",
            is_active=True,
            auto_discovery=True,
        )
        session.add(channel)
        session.commit()
        app_logger.info("Seeded default AI channel: AIHubmix")
    except Exception as e:
        session.rollback()
        app_logger.error(f"Seed AI channels failed: {e}")
    finally:
        if not db:
            session.close()

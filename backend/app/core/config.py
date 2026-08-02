
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "QuantMind AI"
    APP_ENV: str = "production"
    LOG_LEVEL: str = "WARNING"

    DATABASE_URL: str
    REDIS_URL: str

    AI_PROVIDER: Optional[str] = None
    AI_BASE_URL: Optional[str] = None
    AI_API_KEY: Optional[str] = None
    AI_MODEL: Optional[str] = None

    AI_DEFAULT_CHANNEL: Optional[str] = "AIHubmix"
    AI_DEFAULT_MODEL: Optional[str] = None
    AI_ANALYSIS_ENABLED: bool = True
    AI_MAX_TOKENS: int = 4096
    AI_TEMPERATURE: float = 0.7
    AI_RETRY_COUNT: int = 2
    AI_RETRY_DELAY: int = 3

    FEISHU_ENABLED: bool = True
    FEISHU_WEBHOOK_URL: Optional[str] = None
    FEISHU_WEBHOOK: Optional[str] = None

    NOTIFY_MARKET_OVERVIEW_TIME: str = "08:30"
    NOTIFY_RECOMMENDATION_TIME: str = "09:00"
    NOTIFY_DAILY_SUMMARY_TIME: str = "16:30"
    NOTIFY_STRATEGY_REPORT_TIME: str = "18:05"

    TUSHARE_TOKEN: Optional[str] = None
    AKSHARE_ENABLED: bool = True
    FRONTEND_URL: Optional[str] = None
    STOCK_BATCH_SIZE: int = 50
    REQUEST_DELAY_MIN: int = 1
    REQUEST_DELAY_MAX: int = 3
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None

    # 认证配置
    JWT_SECRET: str = "change-this-to-a-random-secret-key-in-production"
    JWT_EXPIRE_HOURS: int = 24
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD_HASH: str = ""  # 通过 .env 设置哈希值

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()


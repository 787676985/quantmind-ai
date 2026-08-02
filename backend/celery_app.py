
from celery import Celery
from app.core.config import settings
from app.core.logger import app_logger

broker_url = settings.CELERY_BROKER_URL or settings.REDIS_URL
result_backend = settings.CELERY_RESULT_BACKEND or settings.REDIS_URL

celery_app = Celery(
    "quantmind",
    broker=broker_url,
    backend=result_backend,
    include=["app.scheduler.tasks"],
)

celery_app.conf.update(
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    result_expires=3600,
    task_track_started=True,
)

celery_app.conf.beat_schedule = {
    "update-stock-list": {
        "task": "app.scheduler.tasks.task_update_stock_list",
        "schedule": "crontab(day_of_week=1, hour=8, minute=0)",
    },
    "update-daily-quotes": {
        "task": "app.scheduler.tasks.task_update_daily_quotes",
        "schedule": "crontab(hour=16, minute=30)",
    },
    "update-fundamentals": {
        "task": "app.scheduler.tasks.task_update_fundamentals",
        "schedule": "crontab(hour=17, minute=0)",
    },
    "update-money-flows": {
        "task": "app.scheduler.tasks.task_update_money_flows",
        "schedule": "crontab(hour=17, minute=30)",
    },
    "daily-strategy-scoring": {
        "task": "app.scheduler.tasks.task_daily_strategy_scoring",
        "schedule": "crontab(hour=18, minute=0)",
    },
    "daily-market-overview": {
        "task": "app.scheduler.tasks.task_daily_market_overview",
        "schedule": "crontab(hour=18, minute=0)",
    },
    "daily-stock-recommendation": {
        "task": "app.scheduler.tasks.task_daily_stock_recommendation",
        "schedule": "crontab(hour=18, minute=30)",
    },
    "daily-risk-warning": {
        "task": "app.scheduler.tasks.task_daily_risk_warning",
        "schedule": "crontab(hour=18, minute=30)",
    },
    "daily-stock-analysis": {
        "task": "app.scheduler.tasks.task_daily_stock_analysis",
        "schedule": "crontab(hour=19, minute=0)",
    },
    "notify-all": {
        "task": "app.scheduler.tasks.task_notify_all",
        "schedule": "crontab(hour=8, minute=0)",
    },
    "notify-market-overview": {
        "task": "app.scheduler.tasks.task_notify_market_overview",
        "schedule": "crontab(hour=8, minute=30)",
    },
    "notify-stock-recommendation": {
        "task": "app.scheduler.tasks.task_notify_stock_recommendation",
        "schedule": "crontab(hour=9, minute=0)",
    },
    "notify-risk-warning": {
        "task": "app.scheduler.tasks.task_notify_risk_warning",
        "schedule": "crontab(hour=9, minute=30)",
    },
    "notify-daily-summary": {
        "task": "app.scheduler.tasks.task_notify_daily_summary",
        "schedule": "crontab(hour=16, minute=30)",
    },
    "notify-strategy-report": {
        "task": "app.scheduler.tasks.task_notify_strategy_report",
        "schedule": "crontab(hour=18, minute=5)",
    },
}

app_logger.info("Celery app initialized")

# 别名：Celery CLI 默认查找名为 app 或 celery 的变量
app = celery_app

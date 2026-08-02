
import redis
import threading
from typing import Optional
from app.core.config import settings
from app.core.logger import app_logger

redis_client: Optional[redis.Redis] = None
_redis_lock = threading.Lock()


def get_redis_client() -> redis.Redis:
    global redis_client
    if redis_client is None:
        with _redis_lock:
            if redis_client is None:
                try:
                    redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
                    redis_client.ping()
                    app_logger.info("Redis connected successfully")
                except Exception as e:
                    app_logger.error(f"Failed to connect to Redis: {e}")
                    raise
    return redis_client


def close_redis_client():
    global redis_client
    with _redis_lock:
        if redis_client is not None:
            redis_client.close()
            redis_client = None
            app_logger.info("Redis connection closed")

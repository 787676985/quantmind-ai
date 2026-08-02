
import pytest
from app.core.config import settings


def test_settings_load():
    assert settings.APP_NAME is not None
    assert settings.DATABASE_URL is not None
    assert settings.REDIS_URL is not None


def test_settings_defaults():
    assert settings.LOG_LEVEL == "INFO"
    assert settings.APP_ENV == "development"


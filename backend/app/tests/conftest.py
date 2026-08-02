
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base


@pytest.fixture
def db_engine():
    """每个测试独立的内存 SQLite 引擎。"""
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine):
    """绑定到内存引擎的会话。"""
    SessionLocalTest = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = SessionLocalTest()
    yield session
    session.close()


@pytest.fixture
def client(db_engine, monkeypatch):
    """使用内存数据库的 FastAPI TestClient。"""
    from fastapi.testclient import TestClient

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)

    monkeypatch.setattr("app.database.session.SessionLocal", TestingSessionLocal)
    monkeypatch.setattr("app.main.init_db", lambda: None)
    monkeypatch.setattr("app.main.seed_ai_channels", lambda: None)
    monkeypatch.setattr("app.database.redis.get_redis_client", lambda: None)
    monkeypatch.setattr("app.database.redis.close_redis_client", lambda: None)

    from app.main import app

    yield TestClient(app)

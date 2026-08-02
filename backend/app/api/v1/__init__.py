
from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.stocks import router as stocks_router
from app.api.v1.quotes import router as quotes_router
from app.api.v1.fundamentals import router as fundamentals_router
from app.api.v1.money_flow import router as money_flow_router
from app.api.v1.strategy import router as strategy_router
from app.api.v1.backtest import router as backtest_router
from app.api.v1.ai_channel import router as ai_channel_router
from app.api.v1.ai_model import router as ai_model_router
from app.api.v1.ai_analysis import router as ai_analysis_router
from app.api.v1.notification import router as notification_router

api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)
api_v1_router.include_router(health_router)
api_v1_router.include_router(stocks_router)
api_v1_router.include_router(quotes_router)
api_v1_router.include_router(fundamentals_router)
api_v1_router.include_router(money_flow_router)
api_v1_router.include_router(strategy_router)
api_v1_router.include_router(backtest_router)
api_v1_router.include_router(ai_channel_router)
api_v1_router.include_router(ai_model_router)
api_v1_router.include_router(ai_analysis_router)
api_v1_router.include_router(notification_router)


from datetime import datetime, timedelta
from typing import Any, Dict
from celery import shared_task
from app.core.config import settings
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.stock import Stock
from app.services.data_source.tushare_client import TushareClient
from app.services.stock_service import StockService
from app.services.quote_service import QuoteService
from app.services.fundamental_service import FundamentalService
from app.services.money_flow_service import MoneyFlowService
from app.models.strategy_score import StrategyScore
from app.services.strategy import create_strategy_manager
from app.services.ai import (
    MarketOverviewService,
    StockRecommendationService,
    RiskWarningService,
    StockAnalysisService,
)
from app.services.notification.notification_service import NotificationService


def _today_str() -> str:
    return datetime.now().strftime("%Y%m%d")


def _is_trade_day(date_str: str) -&gt; bool:
    client = TushareClient()
    result = client.get_trade_cal(start_date=date_str, end_date=date_str)
    if not result["success"] or not result["data"]:
        app_logger.warning(f"Cannot determine trade day for {date_str}, fallback to True")
        return True
    cal = result["data"][0]
    return str(cal.get("is_open")) == "1"


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_update_stock_list(self) -&gt; Dict[str, Any]:
    start_time = datetime.now()
    app_logger.info("[Task] update_stock_list started")
    try:
        service = StockService()
        result = service.sync_stock_list()
        elapsed = (datetime.now() - start_time).total_seconds()
        app_logger.info(f"[Task] update_stock_list finished in {elapsed:.2f}s: {result}")
        return result
    except Exception as exc:
        app_logger.error(f"[Task] update_stock_list failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_update_daily_quotes(self) -&gt; Dict[str, Any]:
    start_time = datetime.now()
    today = _today_str()
    app_logger.info(f"[Task] update_daily_quotes started for {today}")
    try:
        if not _is_trade_day(today):
            app_logger.info(f"{today} is not a trade day, skip")
            return {"success": True, "data": {"skipped": True}, "error": None}

        service = QuoteService()
        result = service.sync_daily_quote_by_date(today)
        elapsed = (datetime.now() - start_time).total_seconds()
        app_logger.info(f"[Task] update_daily_quotes finished in {elapsed:.2f}s: {result}")
        return result
    except Exception as exc:
        app_logger.error(f"[Task] update_daily_quotes failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_update_fundamentals(self) -&gt; Dict[str, Any]:
    start_time = datetime.now()
    today = _today_str()
    app_logger.info(f"[Task] update_fundamentals started for {today}")
    try:
        if not _is_trade_day(today):
            app_logger.info(f"{today} is not a trade day, skip")
            return {"success": True, "data": {"skipped": True}, "error": None}

        service = FundamentalService()
        result = service.sync_fundamental_by_date(today)
        elapsed = (datetime.now() - start_time).total_seconds()
        app_logger.info(f"[Task] update_fundamentals finished in {elapsed:.2f}s: {result}")
        return result
    except Exception as exc:
        app_logger.error(f"[Task] update_fundamentals failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_update_money_flows(self) -&gt; Dict[str, Any]:
    start_time = datetime.now()
    app_logger.info("[Task] update_money_flows started")
    try:
        today = _today_str()
        if not _is_trade_day(today):
            app_logger.info(f"{today} is not a trade day, skip")
            return {"success": True, "data": {"skipped": True}, "error": None}

        db = SessionLocal()
        ts_codes = [row[0] for row in db.query(Stock.ts_code).filter(Stock.is_active == True).all()]
        db.close()

        service = MoneyFlowService()
        result = service.sync_batch_money_flows(ts_codes)
        elapsed = (datetime.now() - start_time).total_seconds()
        app_logger.info(f"[Task] update_money_flows finished in {elapsed:.2f}s: {result}")
        return result
    except Exception as exc:
        app_logger.error(f"[Task] update_money_flows failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_daily_strategy_scoring(self) -> Dict[str, Any]:
    start_time = datetime.now()
    app_logger.info("[Task] daily_strategy_scoring started")
    db = SessionLocal()
    try:
        today = datetime.now().date()
        today_str = today.strftime("%Y%m%d")

        if not _is_trade_day(today_str):
            app_logger.info(f"{today_str} is not a trade day, skip strategy scoring")
            return {"success": True, "data": {"skipped": True}, "error": None}

        ts_codes = [row[0] for row in db.query(Stock.ts_code).filter(Stock.is_active == True).all()]
        app_logger.info(f"[Task] daily_strategy_scoring stocks={len(ts_codes)}")

        manager = create_strategy_manager(db=db)
        success_count = 0
        fail_count = 0
        batch_size = 50

        for i in range(0, len(ts_codes), batch_size):
            batch = ts_codes[i:i + batch_size]
            for ts_code in batch:
                try:
                    total = manager.run_all(ts_code)
                    record = StrategyScore(
                        ts_code=ts_code,
                        trade_date=today,
                        total_score=total.total_score,
                        grade=total.grade,
                        signal=total.signal,
                        group_scores=total.group_scores,
                        strategy_details=[d.model_dump() for d in total.strategy_details],
                        recommend=total.recommend,
                        risk=total.risk,
                    )
                    db.merge(record)
                    success_count += 1
                except Exception as e:
                    fail_count += 1
                    app_logger.error(f"[Task] daily_strategy_scoring failed {ts_code}: {e}")
            db.commit()
            app_logger.info(
                f"[Task] daily_strategy_scoring processed {min(i + batch_size, len(ts_codes))}/{len(ts_codes)}"
            )

        elapsed = (datetime.now() - start_time).total_seconds()
        result = {
            "success": True,
            "data": {
                "total": len(ts_codes),
                "success_count": success_count,
                "fail_count": fail_count,
                "elapsed_seconds": elapsed,
            },
            "error": None,
        }
        app_logger.info(f"[Task] daily_strategy_scoring finished in {elapsed:.2f}s: {result}")
        return result
    except Exception as exc:
        app_logger.error(f"[Task] daily_strategy_scoring failed: {exc}")
        db.rollback()
        raise self.retry(exc=exc)
    finally:
        db.close()


def _ai_enabled() -> bool:
    return getattr(settings, "AI_ANALYSIS_ENABLED", True)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_daily_market_overview(self) -> Dict[str, Any]:
    if not _ai_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "AI analysis disabled"}, "error": None}
    today = _today_str()
    if not _is_trade_day(today):
        return {"success": True, "data": {"skipped": True}, "error": None}
    try:
        service = MarketOverviewService()
        result = service.generate()
        return {"success": result["success"], "data": result.get("content"), "error": result.get("error")}
    except Exception as exc:
        app_logger.error(f"[Task] daily_market_overview failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_daily_stock_recommendation(self) -> Dict[str, Any]:
    if not _ai_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "AI analysis disabled"}, "error": None}
    today = _today_str()
    if not _is_trade_day(today):
        return {"success": True, "data": {"skipped": True}, "error": None}
    try:
        service = StockRecommendationService()
        result = service.recommend(top_n=10)
        return {"success": result["success"], "data": result.get("content"), "error": result.get("error")}
    except Exception as exc:
        app_logger.error(f"[Task] daily_stock_recommendation failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_daily_risk_warning(self) -> Dict[str, Any]:
    if not _ai_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "AI analysis disabled"}, "error": None}
    today = _today_str()
    if not _is_trade_day(today):
        return {"success": True, "data": {"skipped": True}, "error": None}
    try:
        service = RiskWarningService()
        result = service.analyze()
        return {"success": result["success"], "data": result.get("content"), "error": result.get("error")}
    except Exception as exc:
        app_logger.error(f"[Task] daily_risk_warning failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_daily_stock_analysis(self) -> Dict[str, Any]:
    if not _ai_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "AI analysis disabled"}, "error": None}
    today = _today_str()
    if not _is_trade_day(today):
        return {"success": True, "data": {"skipped": True}, "error": None}
    db = SessionLocal()
    try:
        top_records = (
            db.query(StrategyScore)
            .order_by(desc(StrategyScore.trade_date), desc(StrategyScore.total_score))
            .limit(40)
            .all()
        )
        latest_date = top_records[0].trade_date if top_records else None
        if not latest_date:
            return {"success": True, "data": {"skipped": True, "reason": "No strategy scores"}, "error": None}

        ts_codes = []
        seen = set()
        for r in top_records:
            if r.trade_date == latest_date and r.ts_code not in seen:
                seen.add(r.ts_code)
                ts_codes.append(r.ts_code)
            if len(ts_codes) >= 20:
                break

        service = StockAnalysisService(db=db)
        success_count = 0
        fail_count = 0
        for ts_code in ts_codes:
            try:
                result = service.analyze(ts_code)
                if result["success"]:
                    success_count += 1
                else:
                    fail_count += 1
            except Exception as e:
                fail_count += 1
                app_logger.error(f"[Task] daily_stock_analysis failed {ts_code}: {e}")

        return {
            "success": True,
            "data": {"total": len(ts_codes), "success_count": success_count, "fail_count": fail_count},
            "error": None,
        }
    except Exception as exc:
        app_logger.error(f"[Task] daily_stock_analysis failed: {exc}")
        db.rollback()
        raise self.retry(exc=exc)
    finally:
        db.close()


def _notify_enabled() -> bool:
    return getattr(settings, "FEISHU_ENABLED", True)


def _notify_time(config_name: str, default: str) -> str:
    return getattr(settings, config_name, default)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_notify_market_overview(self) -> Dict[str, Any]:
    if not _notify_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "Feishu disabled"}, "error": None}
    try:
        service = NotificationService()
        result = service.send_market_overview()
        return {"success": result.get("success", False), "data": result, "error": result.get("error")}
    except Exception as exc:
        app_logger.error(f"[Task] notify_market_overview failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_notify_stock_recommendation(self) -> Dict[str, Any]:
    if not _notify_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "Feishu disabled"}, "error": None}
    try:
        service = NotificationService()
        result = service.send_stock_recommendation()
        return {"success": result.get("success", False), "data": result, "error": result.get("error")}
    except Exception as exc:
        app_logger.error(f"[Task] notify_stock_recommendation failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_notify_strategy_report(self) -> Dict[str, Any]:
    if not _notify_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "Feishu disabled"}, "error": None}
    try:
        service = NotificationService()
        result = service.send_strategy_report()
        return {"success": result.get("success", False), "data": result, "error": result.get("error")}
    except Exception as exc:
        app_logger.error(f"[Task] notify_strategy_report failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_notify_daily_summary(self) -> Dict[str, Any]:
    if not _notify_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "Feishu disabled"}, "error": None}
    today = _today_str()
    if not _is_trade_day(today):
        return {"success": True, "data": {"skipped": True}, "error": None}
    try:
        service = NotificationService()
        result = service.send_daily_summary()
        return {"success": result.get("success", False), "data": result, "error": result.get("error")}
    except Exception as exc:
        app_logger.error(f"[Task] notify_daily_summary failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_notify_risk_warning(self) -> Dict[str, Any]:
    if not _notify_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "Feishu disabled"}, "error": None}
    today = _today_str()
    if not _is_trade_day(today):
        return {"success": True, "data": {"skipped": True}, "error": None}
    try:
        service = NotificationService()
        result = service.send_risk_warning()
        return {"success": result.get("success", False), "data": result, "error": result.get("error")}
    except Exception as exc:
        app_logger.error(f"[Task] notify_risk_warning failed: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    max_retries=2,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=180
)
def task_notify_all(self) -> Dict[str, Any]:
    if not _notify_enabled():
        return {"success": True, "data": {"skipped": True, "reason": "Feishu disabled"}, "error": None}
    today = _today_str()
    if not _is_trade_day(today):
        return {"success": True, "data": {"skipped": True}, "error": None}
    try:
        service = NotificationService()
        result = service.send_all()
        return {"success": True, "data": result, "error": None}
    except Exception as exc:
        app_logger.error(f"[Task] notify_all failed: {exc}")
        raise self.retry(exc=exc)

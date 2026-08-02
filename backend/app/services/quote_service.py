
from datetime import datetime, date, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.daily_quote import DailyQuote
from app.services.data_source.tushare_client import TushareClient


def _safe_float(value: Any) -&gt; Optional[float]:
    if value is None or value == "" or str(value).lower() in ("nan", "none"):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


class QuoteService:
    def __init__(self, db: Optional[Session] = None):
        self.db: Session = db or SessionLocal()
        self.client = TushareClient()

    def _upsert_quotes(self, records: List[Dict[str, Any]]) -&gt; int:
        upserted = 0
        for idx, item in enumerate(records, 1):
            ts_code = item.get("ts_code")
            trade_date = item.get("trade_date")
            if not ts_code or not trade_date:
                continue

            try:
                trade_date_obj = datetime.strptime(str(trade_date), "%Y%m%d").date()
            except ValueError:
                continue

            stmt = insert(DailyQuote).values(
                ts_code=ts_code,
                trade_date=trade_date_obj,
                open=_safe_float(item.get("open")),
                close=_safe_float(item.get("close")),
                high=_safe_float(item.get("high")),
                low=_safe_float(item.get("low")),
                pre_close=_safe_float(item.get("pre_close")),
                change=_safe_float(item.get("change")),
                pct_chg=_safe_float(item.get("pct_chg")),
                vol=_safe_float(item.get("vol")),
                amount=_safe_float(item.get("amount")),
                created_at=datetime.now(timezone.utc),
            ).on_conflict_do_update(
                index_elements=[DailyQuote.ts_code, DailyQuote.trade_date],
                set_={
                    "open": _safe_float(item.get("open")),
                    "close": _safe_float(item.get("close")),
                    "high": _safe_float(item.get("high")),
                    "low": _safe_float(item.get("low")),
                    "pre_close": _safe_float(item.get("pre_close")),
                    "change": _safe_float(item.get("change")),
                    "pct_chg": _safe_float(item.get("pct_chg")),
                    "vol": _safe_float(item.get("vol")),
                    "amount": _safe_float(item.get("amount")),
                }
            )

            self.db.execute(stmt)
            upserted += 1
            if idx % 1000 == 0:
                app_logger.info(f"[UpsertQuotes] processed {idx}/{len(records)}")

        return upserted

    def sync_daily_quote(
        self,
        ts_code: str,
        start_date: str,
        end_date: str
    ) -&gt; Dict[str, Any]:
        start_time = datetime.now()
        app_logger.info(f"Start syncing daily quote for {ts_code} [{start_date} - {end_date}]")
        try:
            result = self.client.get_daily_quote(ts_code, start_date, end_date)
            if not result["success"]:
                return {"success": False, "data": None, "error": result["error"]}

            records: List[Dict[str, Any]] = result["data"]
            if not records:
                return {"success": True, "data": {"count": 0}, "error": None}

            upserted = self._upsert_quotes(records)
            self.db.commit()
            elapsed = (datetime.now() - start_time).total_seconds()
            app_logger.info(
                f"Daily quote synced for {ts_code}: {upserted} records, elapsed={elapsed:.2f}s"
            )
            return {"success": True, "data": {"count": upserted}, "error": None}
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error syncing daily quote for {ts_code}: {e}")
            return {"success": False, "data": None, "error": str(e)}

    def sync_daily_quote_by_date(self, trade_date: str) -&gt; Dict[str, Any]:
        start_time = datetime.now()
        app_logger.info(f"Start syncing daily quote for date {trade_date}")
        try:
            result = self.client.get_daily_quote_by_date(trade_date)
            if not result["success"]:
                return {"success": False, "data": None, "error": result["error"]}

            records: List[Dict[str, Any]] = result["data"]
            if not records:
                app_logger.warning(f"No daily quote data for date {trade_date}")
                return {"success": True, "data": {"count": 0}, "error": None}

            upserted = self._upsert_quotes(records)
            self.db.commit()
            elapsed = (datetime.now() - start_time).total_seconds()
            app_logger.info(
                f"Daily quote synced for {trade_date}: {upserted} records, elapsed={elapsed:.2f}s"
            )
            return {"success": True, "data": {"count": upserted}, "error": None}
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error syncing daily quote for date {trade_date}: {e}")
            return {"success": False, "data": None, "error": str(e)}


def get_daily_quotes(
    db: Session,
    ts_code: str,
    start_date: str,
    end_date: str
) -&gt; List[Dict[str, Any]]:
    try:
        start = datetime.strptime(start_date, "%Y%m%d").date()
        end = datetime.strptime(end_date, "%Y%m%d").date()
    except ValueError:
        return []

    rows = (
        db.query(DailyQuote)
        .filter(DailyQuote.ts_code == ts_code)
        .filter(DailyQuote.trade_date &gt;= start)
        .filter(DailyQuote.trade_date &lt;= end)
        .order_by(DailyQuote.trade_date.asc())
        .all()
    )
    return [
        {
            "id": r.id,
            "ts_code": r.ts_code,
            "trade_date": r.trade_date.isoformat(),
            "open": r.open,
            "close": r.close,
            "high": r.high,
            "low": r.low,
            "pre_close": r.pre_close,
            "change": r.change,
            "pct_chg": r.pct_chg,
            "vol": r.vol,
            "amount": r.amount,
        }
        for r in rows
    ]

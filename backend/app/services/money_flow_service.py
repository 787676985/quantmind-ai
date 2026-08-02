
import time
from datetime import datetime, date, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.money_flow import MoneyFlow
from app.services.data_source.akshare_client import AKShareClient


def _safe_float(value: Any) -&gt; Optional[float]:
    if value is None or value == "" or str(value).lower() in ("nan", "none"):
        return None
    try:
        v = str(value).replace(",", "").replace("亿", "").replace("万", "")
        return float(v)
    except (ValueError, TypeError):
        return None


def _ts_code_to_market(ts_code: str) -&gt; str:
    suffix = ts_code.split(".")[-1].upper()
    market_map = {"SH": "sh", "SZ": "sz", "BJ": "bj"}
    return market_map.get(suffix, "sz")


class MoneyFlowService:
    def __init__(self, db: Optional[Session] = None):
        self.db: Session = db or SessionLocal()
        self.client = AKShareClient()

    def sync_money_flow(self, ts_code: str) -&gt; Dict[str, Any]:
        try:
            market = _ts_code_to_market(ts_code)
            result = self.client.get_money_flow(ts_code, market)
            if not result["success"]:
                return {"success": False, "data": None, "error": result["error"]}

            records: List[Dict[str, Any]] = result["data"]
            if not records:
                return {"success": True, "data": {"count": 0}, "error": None}

            upserted = self._upsert_records(records, ts_code)
            self.db.commit()
            return {"success": True, "data": {"count": upserted}, "error": None}
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error syncing money flow for {ts_code}: {e}")
            return {"success": False, "data": None, "error": str(e)}

    def _upsert_records(
        self,
        records: List[Dict[str, Any]],
        ts_code: str
    ) -&gt; int:
        upserted = 0
        for item in records:
            date_value = item.get("日期") or item.get("date")
            if not date_value:
                continue

            try:
                trade_date_obj = datetime.strptime(str(date_value), "%Y%m%d").date()
            except ValueError:
                continue

            stmt = insert(MoneyFlow).values(
                ts_code=ts_code,
                trade_date=trade_date_obj,
                main_net_inflow=_safe_float(item.get("主力净流入-净额")),
                main_net_inflow_pct=_safe_float(item.get("主力净流入-净占比")),
                super_large_net_inflow=_safe_float(item.get("超大单净流入-净额")),
                large_net_inflow=_safe_float(item.get("大单净流入-净额")),
                medium_net_inflow=_safe_float(item.get("中单净流入-净额")),
                small_net_inflow=_safe_float(item.get("小单净流入-净额")),
                created_at=datetime.now(timezone.utc),
            ).on_conflict_do_update(
                index_elements=[MoneyFlow.ts_code, MoneyFlow.trade_date],
                set_={
                    "main_net_inflow": _safe_float(item.get("主力净流入-净额")),
                    "main_net_inflow_pct": _safe_float(item.get("主力净流入-净占比")),
                    "super_large_net_inflow": _safe_float(item.get("超大单净流入-净额")),
                    "large_net_inflow": _safe_float(item.get("大单净流入-净额")),
                    "medium_net_inflow": _safe_float(item.get("中单净流入-净额")),
                    "small_net_inflow": _safe_float(item.get("小单净流入-净额")),
                }
            )

            self.db.execute(stmt)
            upserted += 1

        return upserted

    def sync_batch_money_flows(self, ts_codes: List[str]) -&gt; Dict[str, Any]:
        start_time = datetime.now()
        app_logger.info(f"Start syncing money flows for {len(ts_codes)} stocks")

        batch_size = settings.STOCK_BATCH_SIZE
        delay = settings.REQUEST_DELAY_MIN
        success_count = 0
        failed_count = 0

        for idx, ts_code in enumerate(ts_codes, 1):
            result = self.sync_money_flow(ts_code)
            if result["success"]:
                success_count += 1
            else:
                failed_count += 1
                app_logger.warning(f"[{idx}/{len(ts_codes)}] Failed to sync {ts_code}: {result['error']}")

            if idx % batch_size == 0:
                app_logger.info(f"[SyncMoneyFlow] progress {idx}/{len(ts_codes)}")
                time.sleep(delay)

        elapsed = (datetime.now() - start_time).total_seconds()
        app_logger.info(
            f"Money flows synced: success={success_count}, failed={failed_count}, elapsed={elapsed:.2f}s"
        )
        return {
            "success": True,
            "data": {"total": len(ts_codes), "success": success_count, "failed": failed_count},
            "error": None
        }


def get_money_flows(
    db: Session,
    ts_code: str,
    days: int = 5
) -&gt; List[Dict[str, Any]]:
    rows = (
        db.query(MoneyFlow)
        .filter(MoneyFlow.ts_code == ts_code)
        .order_by(MoneyFlow.trade_date.desc())
        .limit(days)
        .all()
    )
    return [
        {
            "id": r.id,
            "ts_code": r.ts_code,
            "trade_date": r.trade_date.isoformat(),
            "main_net_inflow": r.main_net_inflow,
            "main_net_inflow_pct": r.main_net_inflow_pct,
            "super_large_net_inflow": r.super_large_net_inflow,
            "large_net_inflow": r.large_net_inflow,
            "medium_net_inflow": r.medium_net_inflow,
            "small_net_inflow": r.small_net_inflow,
        }
        for r in rows
    ]

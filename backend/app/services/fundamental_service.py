
from datetime import datetime, date, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.fundamental import Fundamental
from app.services.data_source.akshare_client import AKShareClient


def _safe_float(value: Any) -&gt; Optional[float]:
    if value is None or value == "" or str(value).lower() in ("nan", "none", "-"):
        return None
    try:
        v = str(value).replace(",", "").replace("亿", "").replace("万", "")
        return float(v)
    except (ValueError, TypeError):
        return None


def _code_to_ts_code(code: str) -&gt; str:
    symbol = str(code).strip()
    if symbol.startswith("6"):
        return f"{symbol}.SH"
    elif symbol.startswith(("0", "3")):
        return f"{symbol}.SZ"
    elif symbol.startswith(("4", "8")):
        return f"{symbol}.BJ"
    return symbol


class FundamentalService:
    def __init__(self, db: Optional[Session] = None):
        self.db: Session = db or SessionLocal()
        self.client = AKShareClient()

    def sync_fundamental_by_date(self, trade_date: str) -&gt; Dict[str, Any]:
        start_time = datetime.now()
        app_logger.info(f"Start syncing fundamentals for date {trade_date}")
        try:
            result = self.client.get_spot_em()
            if not result["success"]:
                return {"success": False, "data": None, "error": result["error"]}

            records: List[Dict[str, Any]] = result["data"]
            if not records:
                app_logger.warning(f"No spot data returned from AKShare for date {trade_date}")
                return {"success": True, "data": {"count": 0}, "error": None}

            try:
                trade_date_obj = datetime.strptime(trade_date, "%Y%m%d").date()
            except ValueError:
                return {"success": False, "data": None, "error": f"Invalid trade_date: {trade_date}"}

            upserted = 0
            for idx, item in enumerate(records, 1):
                code = item.get("代码")
                if not code:
                    continue
                ts_code = _code_to_ts_code(code)

                stmt = insert(Fundamental).values(
                    ts_code=ts_code,
                    trade_date=trade_date_obj,
                    pe=_safe_float(item.get("市盈率-动态")),
                    pb=_safe_float(item.get("市净率")),
                    total_mv=_safe_float(item.get("总市值")),
                    circ_mv=_safe_float(item.get("流通市值")),
                    turnover_rate=_safe_float(item.get("换手率")),
                    volume_ratio=_safe_float(item.get("量比")),
                    created_at=datetime.now(timezone.utc),
                ).on_conflict_do_update(
                    index_elements=[Fundamental.ts_code, Fundamental.trade_date],
                    set_={
                        "pe": _safe_float(item.get("市盈率-动态")),
                        "pb": _safe_float(item.get("市净率")),
                        "total_mv": _safe_float(item.get("总市值")),
                        "circ_mv": _safe_float(item.get("流通市值")),
                        "turnover_rate": _safe_float(item.get("换手率")),
                        "volume_ratio": _safe_float(item.get("量比")),
                    }
                )

                self.db.execute(stmt)
                upserted += 1
                if idx % 1000 == 0:
                    app_logger.info(f"[UpsertFundamentals] processed {idx}/{len(records)}")

            self.db.commit()
            elapsed = (datetime.now() - start_time).total_seconds()
            app_logger.info(
                f"Fundamentals synced for {trade_date}: {upserted} records, elapsed={elapsed:.2f}s"
            )
            return {"success": True, "data": {"count": upserted}, "error": None}
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error syncing fundamentals for date {trade_date}: {e}")
            return {"success": False, "data": None, "error": str(e)}


def get_fundamentals(
    db: Session,
    ts_code: str,
    days: int = 5
) -&gt; List[Dict[str, Any]]:
    rows = (
        db.query(Fundamental)
        .filter(Fundamental.ts_code == ts_code)
        .order_by(Fundamental.trade_date.desc())
        .limit(days)
        .all()
    )
    return [
        {
            "id": r.id,
            "ts_code": r.ts_code,
            "trade_date": r.trade_date.isoformat(),
            "pe": r.pe,
            "pb": r.pb,
            "total_mv": r.total_mv,
            "circ_mv": r.circ_mv,
            "turnover_rate": r.turnover_rate,
            "volume_ratio": r.volume_ratio,
        }
        for r in rows
    ]

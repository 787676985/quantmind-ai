
from datetime import datetime, date, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.stock import Stock
from app.services.data_source.tushare_client import TushareClient


def _ts_code_to_market(ts_code: str) -&gt; str:
    suffix = ts_code.split(".")[-1].upper()
    return suffix


def _parse_date(value: Any) -&gt; Optional[date]:
    if value is None or value == "" or str(value).lower() == "nan":
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


class StockService:
    def __init__(self, db: Optional[Session] = None):
        self.db: Session = db or SessionLocal()
        self.client = TushareClient()

    def sync_stock_list(self) -&gt; Dict[str, Any]:
        start_time = datetime.now()
        app_logger.info("Start syncing stock list from Tushare")
        try:
            result = self.client.get_stock_list()
            if not result["success"]:
                app_logger.error(f"Failed to fetch stock list: {result['error']}")
                return {"success": False, "data": None, "error": result["error"]}

            records: List[Dict[str, Any]] = result["data"]
            if not records:
                app_logger.warning("No stock list data returned from Tushare")
                return {"success": True, "data": {"count": 0}, "error": None}

            upserted = 0
            for idx, item in enumerate(records, 1):
                ts_code = item.get("ts_code")
                if not ts_code:
                    continue

                market = _ts_code_to_market(ts_code)
                symbol = item.get("symbol", ts_code.split(".")[0])
                name = item.get("name", "")
                industry = item.get("industry")
                list_date = _parse_date(item.get("list_date"))
                delist_date = _parse_date(item.get("delist_date"))
                is_active = delist_date is None

                stmt = insert(Stock).values(
                    ts_code=ts_code,
                    symbol=symbol,
                    name=name,
                    market=market,
                    industry=industry,
                    list_date=list_date,
                    delist_date=delist_date,
                    is_active=is_active,
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc),
                ).on_conflict_do_update(
                    index_elements=[Stock.ts_code],
                    set_={
                        "symbol": symbol,
                        "name": name,
                        "market": market,
                        "industry": industry,
                        "list_date": list_date,
                        "delist_date": delist_date,
                        "is_active": is_active,
                        "updated_at": datetime.now(timezone.utc),
                    }
                )

                self.db.execute(stmt)
                upserted += 1
                if idx % 100 == 0:
                    app_logger.info(f"[SyncStockList] processed {idx}/{len(records)}")

            self.db.commit()
            elapsed = (datetime.now() - start_time).total_seconds()
            app_logger.info(f"Stock list synced: {upserted} records, elapsed={elapsed:.2f}s")
            return {"success": True, "data": {"count": upserted}, "error": None}

        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error syncing stock list: {e}")
            return {"success": False, "data": None, "error": str(e)}


def get_stock_list(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
    industry: Optional[str] = None
) -&gt; Dict[str, Any]:
    query = db.query(Stock)
    if keyword:
        escaped_keyword = keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.filter(
            (Stock.ts_code.ilike(f"%{escaped_keyword}%", escape="\\")) |
            (Stock.symbol.ilike(f"%{escaped_keyword}%", escape="\\")) |
            (Stock.name.ilike(f"%{escaped_keyword}%", escape="\\"))
        )
    if industry:
        query = query.filter(Stock.industry == industry)

    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "success": True,
        "data": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [{
                "id": s.id,
                "ts_code": s.ts_code,
                "symbol": s.symbol,
                "name": s.name,
                "market": s.market,
                "industry": s.industry,
                "list_date": s.list_date.isoformat() if s.list_date else None,
                "delist_date": s.delist_date.isoformat() if s.delist_date else None,
                "is_active": s.is_active,
            } for s in items]
        },
        "error": None
    }


def get_stock_by_ts_code(db: Session, ts_code: str) -&gt; Optional[Dict[str, Any]]:
    stock = db.query(Stock).filter(Stock.ts_code == ts_code).first()
    if not stock:
        return None
    return {
        "id": stock.id,
        "ts_code": stock.ts_code,
        "symbol": stock.symbol,
        "name": stock.name,
        "market": stock.market,
        "industry": stock.industry,
        "list_date": stock.list_date.isoformat() if stock.list_date else None,
        "delist_date": stock.delist_date.isoformat() if stock.delist_date else None,
        "is_active": stock.is_active,
    }


import time
from typing import Any, Dict, Optional
import pandas as pd
import tushare as ts
from app.core.config import settings
from app.core.logger import app_logger


class TushareClient:
    def __init__(self):
        self.token: Optional[str] = settings.TUSHARE_TOKEN
        self.pro: Optional[Any] = None
        if self.token:
            try:
                ts.set_token(self.token)
                self.pro = ts.pro_api()
                app_logger.info("Tushare client initialized successfully")
            except Exception as e:
                app_logger.error(f"Failed to initialize Tushare client: {e}")
                self.pro = None
        else:
            app_logger.warning("TUSHARE_TOKEN is not configured")

    def _is_ready(self) -&gt; bool:
        if self.pro is None:
            app_logger.error("Tushare client is not initialized, check TUSHARE_TOKEN")
            return False
        return True

    def _call_api(
        self,
        api_name: str,
        **kwargs: Any
    ) -&gt; Dict[str, Any]:
        if not self._is_ready():
            return {"success": False, "data": None, "error": "Tushare client not initialized"}

        start_time = time.time()
        try:
            func = getattr(self.pro, api_name)
            df: pd.DataFrame = func(**kwargs)
            elapsed = time.time() - start_time
            rows = len(df) if df is not None else 0
            app_logger.info(
                f"Tushare API [{api_name}] kwargs={kwargs} elapsed={elapsed:.2f}s rows={rows}"
            )

            data = df.to_dict(orient="records") if df is not None and rows &gt; 0 else []
            return {"success": True, "data": data, "error": None}
        except Exception as e:
            elapsed = time.time() - start_time
            app_logger.error(
                f"Tushare API [{api_name}] kwargs={kwargs} elapsed={elapsed:.2f}s error={e}"
            )
            return {"success": False, "data": None, "error": str(e)}

    def get_stock_list(self) -&gt; Dict[str, Any]:
        return self._call_api(
            "stock_basic",
            exchange="",
            list_status="L",
            fields="ts_code,symbol,name,area,industry,list_date,delist_date"
        )

    def get_trade_cal(self, start_date: str, end_date: str) -&gt; Dict[str, Any]:
        return self._call_api(
            "trade_cal",
            exchange="",
            start_date=start_date,
            end_date=end_date
        )

    def get_daily_quote(
        self,
        ts_code: str,
        start_date: str,
        end_date: str
    ) -&gt; Dict[str, Any]:
        return self._call_api(
            "daily",
            ts_code=ts_code,
            start_date=start_date,
            end_date=end_date
        )

    def get_daily_quote_by_date(self, trade_date: str) -&gt; Dict[str, Any]:
        return self._call_api(
            "daily",
            trade_date=trade_date
        )

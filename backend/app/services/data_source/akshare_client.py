
import time
from typing import Any, Dict, List, Optional
import pandas as pd
from app.core.config import settings
from app.core.logger import app_logger


class AKShareClient:
    def __init__(self):
        self.enabled: bool = settings.AKSHARE_ENABLED
        self.ak: Optional[Any] = None
        if self.enabled:
            try:
                import akshare as ak
                self.ak = ak
                app_logger.info("AKShare client initialized successfully")
            except Exception as e:
                app_logger.error(f"Failed to initialize AKShare client: {e}")
                self.ak = None
        else:
            app_logger.info("AKShare is disabled")

    def _is_ready(self) -&gt; bool:
        if self.ak is None:
            app_logger.error("AKShare client is not initialized")
            return False
        return True

    @staticmethod
    def _to_records(df: Optional[pd.DataFrame]) -&gt; List[Dict[str, Any]]:
        if df is None or df.empty:
            return []
        return df.to_dict(orient="records")

    def _call_api(
        self,
        api_name: str,
        **kwargs: Any
    ) -&gt; Dict[str, Any]:
        if not self._is_ready():
            return {"success": False, "data": None, "error": "AKShare client not initialized"}

        start_time = time.time()
        try:
            func = getattr(self.ak, api_name)
            df: pd.DataFrame = func(**kwargs)
            elapsed = time.time() - start_time
            records = self._to_records(df)
            app_logger.info(
                f"AKShare API [{api_name}] kwargs={kwargs} elapsed={elapsed:.2f}s rows={len(records)}"
            )
            return {"success": True, "data": records, "error": None}
        except Exception as e:
            elapsed = time.time() - start_time
            app_logger.error(
                f"AKShare API [{api_name}] kwargs={kwargs} elapsed={elapsed:.2f}s error={e}"
            )
            return {"success": False, "data": None, "error": str(e)}

    def get_money_flow(self, ts_code: str, market: str) -&gt; Dict[str, Any]:
        symbol = ts_code.split(".")[0]
        return self._call_api(
            "stock_individual_fund_flow",
            stock=symbol,
            market=market
        )

    def get_money_flow_rank(self) -&gt; Dict[str, Any]:
        return self._call_api("stock_fund_flow_individual")

    def get_stock_info(self, symbol: str) -&gt; Dict[str, Any]:
        return self._call_api("stock_individual_info_em", symbol=symbol)

    def get_spot_em(self) -&gt; Dict[str, Any]:
        return self._call_api("stock_zh_a_spot_em")

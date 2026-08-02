
from typing import Any, Dict, List
from app.core.logger import app_logger
from app.schemas.strategy import StrategyResult
from app.services.strategy.base import BaseStrategy
from app.services.data_source.akshare_client import AKShareClient


class SectorRotationStrategy(BaseStrategy):
    name = "板块轮动"
    description = "基于所属行业涨跌幅排名和资金流向的题材面策略"
    weight = 0.10
    group = "sector"

    def calculate(
        self,
        ts_code: str,
        quotes: List[Dict[str, Any]],
        fundamentals: List[Dict[str, Any]],
        money_flows: List[Dict[str, Any]]
    ) -&gt; StrategyResult:
        symbol = ts_code.split(".")[0]
        industry = None
        if fundamentals:
            industry = fundamentals[0].get("industry")

        detail: Dict[str, Any] = {
            "ts_code": ts_code,
            "industry": industry,
        }

        try:
            client = AKShareClient()
            info = client.get_stock_info(symbol)
            if info["success"] and info["data"]:
                for item in info["data"]:
                    if item.get("item") == "行业":
                        industry = str(item.get("value", "")).strip()
                        detail["industry_from_akshare"] = industry
                        break

            score = 50.0
            if not industry:
                detail["industry_not_found"] = True
                return StrategyResult(
                    ts_code=ts_code,
                    strategy_name=self.name,
                    score=50.0,
                    signal="hold",
                    detail=detail
                )

            rank_result = client.ak.stock_sector_spot(sector=industry) if client.ak else None
            if rank_result is not None:
                detail["sector_data_available"] = True
                score += 10
            else:
                detail["sector_data_available"] = False

        except Exception as e:
            app_logger.warning(f"SectorRotationStrategy failed for {ts_code}: {e}")
            detail["error"] = str(e)
            return StrategyResult(
                ts_code=ts_code,
                strategy_name=self.name,
                score=50.0,
                signal="hold",
                detail=detail
            )

        score = max(0.0, min(100.0, score))
        return StrategyResult(
            ts_code=ts_code,
            strategy_name=self.name,
            score=score,
            signal=self._signal_from_score(score),
            detail=detail
        )

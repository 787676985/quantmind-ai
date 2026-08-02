
from typing import Any, Dict, List
from app.schemas.strategy import StrategyResult
from app.services.strategy.base import BaseStrategy


class MultiFactorStrategy(BaseStrategy):
    name = "多因子评分"
    description = "基于 ROE、净利润增长、营收增长、毛利率、PE、PB 的基本面评分"
    weight = 0.4
    group = "fundamental"

    def calculate(
        self,
        ts_code: str,
        quotes: List[Dict[str, Any]],
        fundamentals: List[Dict[str, Any]],
        money_flows: List[Dict[str, Any]]
    ) -&gt; StrategyResult:
        latest = fundamentals[0] if fundamentals else {}

        roe = self._get_value(latest, "roe")
        net_profit_yoy = self._get_value(latest, "net_profit_yoy")
        revenue_yoy = self._get_value(latest, "revenue_yoy")
        gross_margin = self._get_value(latest, "gross_margin")
        pe = self._get_value(latest, "pe")
        pb = self._get_value(latest, "pb")

        detail = {
            "roe": roe,
            "net_profit_yoy": net_profit_yoy,
            "revenue_yoy": revenue_yoy,
            "gross_margin": gross_margin,
            "pe": pe,
            "pb": pb,
        }

        detail["roe_score"] = self._score_roe(roe)
        detail["net_profit_score"] = self._score_net_profit_yoy(net_profit_yoy)
        detail["revenue_score"] = self._score_revenue_yoy(revenue_yoy)
        detail["gross_margin_score"] = self._score_gross_margin(gross_margin)
        detail["pe_score"] = self._score_pe(pe)
        detail["pb_score"] = self._score_pb(pb)

        total = sum([
            detail["roe_score"],
            detail["net_profit_score"],
            detail["revenue_score"],
            detail["gross_margin_score"],
            detail["pe_score"],
            detail["pb_score"],
        ])
        detail["total"] = total

        return StrategyResult(
            ts_code=ts_code,
            strategy_name=self.name,
            score=total,
            signal=self._signal_from_score(total),
            detail=detail
        )

    @staticmethod
    def _get_value(data: Dict[str, Any], key: str) -&gt; float:
        value = data.get(key)
        if value is None or value == "" or str(value).lower() == "nan":
            return 0.0
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0

    @staticmethod
    def _score_roe(roe: float) -&gt; float:
        if roe &gt;= 20:
            return 25
        if roe &gt;= 5:
            return 25 * (roe - 5) / 15
        return 0.0

    @staticmethod
    def _score_net_profit_yoy(value: float) -&gt; float:
        if value &gt;= 30:
            return 25
        if value &gt; 0:
            return 25 * value / 30
        return 0.0

    @staticmethod
    def _score_revenue_yoy(value: float) -&gt; float:
        if value &gt;= 20:
            return 15
        if value &gt; 0:
            return 15 * value / 20
        return 0.0

    @staticmethod
    def _score_gross_margin(value: float) -&gt; float:
        if value &gt;= 50:
            return 15
        if value &gt; 0:
            return 15 * value / 50
        return 0.0

    @staticmethod
    def _score_pe(pe: float) -&gt; float:
        if 10 &lt;= pe &lt;= 25:
            return 10
        if pe &lt;= 0:
            return 5
        if pe &lt; 10:
            return max(0, 10 - (10 - pe) * 0.5)
        return max(0, 10 - (pe - 25) * 0.3)

    @staticmethod
    def _score_pb(pb: float) -&gt; float:
        if 1 &lt;= pb &lt;= 3:
            return 10
        if pb &lt; 1:
            return max(0, 10 - (1 - pb) * 3)
        return max(0, 10 - (pb - 3) * 2)

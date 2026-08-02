
from typing import Any, Dict, List
from app.schemas.strategy import StrategyResult
from app.services.strategy.base import BaseStrategy


class MoneyFlowStrategy(BaseStrategy):
    name = "资金流入"
    description = "基于主力资金净流入、连续净流入天数和超大单趋势的资金面策略"
    weight = 0.20
    group = "money_flow"

    def calculate(
        self,
        ts_code: str,
        quotes: List[Dict[str, Any]],
        fundamentals: List[Dict[str, Any]],
        money_flows: List[Dict[str, Any]]
    ) -&gt; StrategyResult:
        flows = self._extract_flows(money_flows)
        detail: Dict[str, Any] = {"flow_count": len(flows)}

        if not flows:
            detail["insufficient_data"] = True
            return StrategyResult(
                ts_code=ts_code,
                strategy_name=self.name,
                score=50.0,
                signal="hold",
                detail=detail
            )

        main_net_inflows = [f["main_net_inflow"] for f in flows]
        main_net_inflow_pcts = [f["main_net_inflow_pct"] for f in flows]
        super_large_inflows = [f["super_large_net_inflow"] for f in flows]

        consecutive_in = 0
        for value in main_net_inflows:
            if value &gt; 0:
                consecutive_in += 1
            else:
                break

        latest_pct = main_net_inflow_pcts[0] if main_net_inflow_pcts else 0
        latest_super = super_large_inflows[0] if super_large_inflows else 0
        last_3_sum = sum(main_net_inflows[:3])
        last_5_sum = sum(main_net_inflows[:5])

        detail.update({
            "consecutive_in": consecutive_in,
            "latest_main_pct": round(latest_pct, 2) if latest_pct else None,
            "latest_super_large": round(latest_super, 2) if latest_super else None,
            "last_3_sum": round(last_3_sum, 2) if last_3_sum else None,
            "last_5_sum": round(last_5_sum, 2) if last_5_sum else None,
        })

        score = 50.0

        if consecutive_in &gt;= 5:
            score += 50
        elif consecutive_in &gt;= 3:
            score += 30

        if latest_pct &gt; 10:
            score += 20
        elif latest_pct &gt; 5:
            score += 10

        if latest_super &gt; 0:
            score += 15

        if main_net_inflows and main_net_inflows[0] &lt; 0:
            score -= 15
        if last_3_sum &lt; 0:
            score -= 20

        score = max(0.0, min(100.0, score))
        return StrategyResult(
            ts_code=ts_code,
            strategy_name=self.name,
            score=score,
            signal=self._signal_from_score(score),
            detail=detail
        )

    @staticmethod
    def _extract_flows(money_flows: List[Dict[str, Any]]) -&gt; List[Dict[str, float]]:
        flows = []
        for f in sorted(money_flows, key=lambda x: x.get("trade_date", ""), reverse=True):
            try:
                flows.append({
                    "main_net_inflow": float(f.get("main_net_inflow", 0) or 0),
                    "main_net_inflow_pct": float(f.get("main_net_inflow_pct", 0) or 0),
                    "super_large_net_inflow": float(f.get("super_large_net_inflow", 0) or 0),
                })
            except (ValueError, TypeError):
                pass
        return flows

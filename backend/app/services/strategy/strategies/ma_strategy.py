
from typing import Any, Dict, List
from app.schemas.strategy import StrategyResult
from app.services.strategy.base import BaseStrategy


class MAStrategy(BaseStrategy):
    name = "均线策略"
    description = "基于 MA5/MA10/MA20/MA60 的均线排列与金叉死叉信号"
    weight = 0.10
    group = "technical"

    def calculate(
        self,
        ts_code: str,
        quotes: List[Dict[str, Any]],
        fundamentals: List[Dict[str, Any]],
        money_flows: List[Dict[str, Any]]
    ) -&gt; StrategyResult:
        closes = self._extract_closes(quotes)
        score = 50.0
        detail: Dict[str, Any] = {"close_count": len(closes)}

        if len(closes) &lt; 60:
            detail["insufficient_data"] = True
            return StrategyResult(
                ts_code=ts_code,
                strategy_name=self.name,
                score=50.0,
                signal="hold",
                detail=detail
            )

        ma5 = sum(closes[:5]) / 5
        ma10 = sum(closes[:10]) / 10
        ma20 = sum(closes[:20]) / 20
        ma60 = sum(closes[:60]) / 60
        current = closes[0]

        detail.update({
            "ma5": round(ma5, 3),
            "ma10": round(ma10, 3),
            "ma20": round(ma20, 3),
            "ma60": round(ma60, 3),
            "current": round(current, 3),
        })

        if ma5 &gt; ma10 &gt; ma20 &gt; ma60:
            score += 40
            detail["arrangement"] = "bullish"
        elif ma5 &lt; ma10 &lt; ma20 &lt; ma60:
            score -= 20
            detail["arrangement"] = "bearish"
        else:
            detail["arrangement"] = "neutral"

        if current &gt; ma20:
            score += 20
            detail["above_ma20"] = True
        else:
            detail["above_ma20"] = False

        if current &gt; ma60:
            score += 10
            detail["above_ma60"] = True
        else:
            detail["above_ma60"] = False

        if len(closes) &gt;= 6:
            prev_ma5 = sum(closes[1:6]) / 5
            prev_ma10 = sum(closes[1:11]) / 10
            if ma5 &gt; ma10 and prev_ma5 &lt;= prev_ma10:
                score += 20
                detail["golden_cross"] = True
            elif ma5 &lt; ma10 and prev_ma5 &gt;= prev_ma10:
                score -= 20
                detail["death_cross"] = True
            else:
                detail["golden_cross"] = False
                detail["death_cross"] = False

        distance_to_ma20 = (current - ma20) / ma20 if ma20 else 0
        if distance_to_ma20 &lt;= 0.20:
            score += 10
            detail["ma20_distance_ok"] = True
        else:
            score -= 10
            detail["ma20_distance_ok"] = False
        detail["ma20_distance"] = round(distance_to_ma20, 4)

        score = max(0.0, min(100.0, score))
        return StrategyResult(
            ts_code=ts_code,
            strategy_name=self.name,
            score=score,
            signal=self._signal_from_score(score),
            detail=detail
        )

    @staticmethod
    def _extract_closes(quotes: List[Dict[str, Any]]) -&gt; List[float]:
        closes = []
        for q in sorted(quotes, key=lambda x: x.get("trade_date", ""), reverse=True):
            close = q.get("close")
            if close is not None:
                try:
                    closes.append(float(close))
                except (ValueError, TypeError):
                    pass
        return closes

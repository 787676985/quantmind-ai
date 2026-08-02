
from typing import Any, Dict, List
from app.schemas.strategy import StrategyResult
from app.services.strategy.base import BaseStrategy


class MACDStrategy(BaseStrategy):
    name = "MACD策略"
    description = "基于 EMA12/EMA26 的 MACD 金叉死叉与背离信号"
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
        detail: Dict[str, Any] = {"close_count": len(closes)}

        if len(closes) &lt; 35:
            detail["insufficient_data"] = True
            return StrategyResult(
                ts_code=ts_code,
                strategy_name=self.name,
                score=50.0,
                signal="hold",
                detail=detail
            )

        closes = closes[::-1]
        ema12 = self._ema(closes, 12)
        ema26 = self._ema(closes, 26)
        dif = [a - b for a, b in zip(ema12, ema26)]
        dea = self._ema(dif, 9)
        macd = [(d - e) * 2 for d, e in zip(dif, dea)]

        current_dif = dif[-1]
        current_dea = dea[-1]
        current_macd = macd[-1]

        detail.update({
            "dif": round(current_dif, 4),
            "dea": round(current_dea, 4),
            "macd": round(current_macd, 4),
        })

        score = 50.0

        if current_dif &gt; 0 and current_dea &gt; 0:
            score += 30
            detail["bull_market"] = True
        else:
            detail["bull_market"] = False

        if current_dif &gt; current_dea:
            score += 30
            detail["dif_above_dea"] = True
        else:
            detail["dif_above_dea"] = False

        if len(dif) &gt;= 6 and len(dea) &gt;= 6:
            golden_cross = False
            for i in range(-5, 0):
                if dif[i] &gt; dea[i] and dif[i - 1] &lt;= dea[i - 1]:
                    golden_cross = True
                    break
            if golden_cross:
                score += 20
                detail["recent_golden_cross"] = True
            else:
                detail["recent_golden_cross"] = False

        if len(macd) &gt;= 2:
            if macd[-1] &gt; 0 &gt; macd[-2]:
                score += 10
                detail["macd_turn_positive"] = True
            else:
                detail["macd_turn_positive"] = False

        divergence = self._detect_divergence(closes, dif)
        if divergence == "bottom":
            score += 10
            detail["divergence"] = "bottom"
        elif divergence == "top":
            score -= 20
            detail["divergence"] = "top"
        else:
            detail["divergence"] = "none"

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

    @staticmethod
    def _ema(values: List[float], period: int) -&gt; List[float]:
        if len(values) &lt; period:
            return values[:]
        multiplier = 2 / (period + 1)
        ema = [sum(values[:period]) / period]
        for price in values[period:]:
            ema.append((price - ema[-1]) * multiplier + ema[-1])
        return ema

    @staticmethod
    def _detect_divergence(prices: List[float], dif: List[float]) -&gt; str:
        if len(prices) &lt; 20 or len(dif) &lt; 20:
            return "none"

        recent_prices = prices[-10:]
        recent_dif = dif[-10:]
        prev_prices = prices[-20:-10]
        prev_dif = dif[-20:-10]

        if min(recent_prices) &lt; min(prev_prices) and min(recent_dif) &gt; min(prev_dif):
            return "bottom"
        if max(recent_prices) &gt; max(prev_prices) and max(recent_dif) &lt; max(prev_dif):
            return "top"
        return "none"

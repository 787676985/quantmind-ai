
from typing import Any, Dict, List
from app.schemas.strategy import StrategyResult
from app.services.strategy.base import BaseStrategy


class VolumeBreakoutStrategy(BaseStrategy):
    name = "放量突破"
    description = "基于成交量放量与价格突破前期高点的动量策略"
    weight = 0.10
    group = "technical"

    def calculate(
        self,
        ts_code: str,
        quotes: List[Dict[str, Any]],
        fundamentals: List[Dict[str, Any]],
        money_flows: List[Dict[str, Any]]
    ) -&gt; StrategyResult:
        bars = self._extract_bars(quotes)
        detail: Dict[str, Any] = {"bar_count": len(bars)}

        if len(bars) &lt; 60:
            detail["insufficient_data"] = True
            return StrategyResult(
                ts_code=ts_code,
                strategy_name=self.name,
                score=50.0,
                signal="hold",
                detail=detail
            )

        current = bars[0]
        avg_vol_5 = sum(b["vol"] for b in bars[:5]) / 5
        high_20 = max(b["high"] for b in bars[:20])
        high_60 = max(b["high"] for b in bars[:60])
        low_20 = min(b["low"] for b in bars[:20])
        prev_close = bars[1]["close"] if len(bars) &gt; 1 else current["pre_close"]

        volume_ratio = current["vol"] / avg_vol_5 if avg_vol_5 else 0
        pct_chg = (current["close"] - prev_close) / prev_close if prev_close else 0

        detail.update({
            "current_close": current["close"],
            "avg_vol_5": round(avg_vol_5, 2),
            "volume_ratio": round(volume_ratio, 2),
            "high_20": round(high_20, 2),
            "high_60": round(high_60, 2),
            "pct_chg": round(pct_chg * 100, 2),
        })

        score = 50.0

        if volume_ratio &gt; 2.0:
            score += 30
            detail["volume_burst"] = True
        elif volume_ratio &gt; 1.5:
            score += 20
            detail["volume_burst"] = "moderate"
        elif volume_ratio &gt; 1.0:
            score += 10
            detail["volume_burst"] = "slight"
        elif volume_ratio &lt; 0.7:
            score -= 10
            detail["volume_shrink"] = True
        else:
            detail["volume_normal"] = True

        if current["close"] &gt; high_20:
            score += 30
            detail["break_20_high"] = True
        else:
            detail["break_20_high"] = False

        if current["close"] &gt; high_60:
            score += 20
            detail["break_60_high"] = True
        else:
            detail["break_60_high"] = False

        if pct_chg &gt; 0.03:
            score += 10
            detail["strong_rise"] = True
        else:
            detail["strong_rise"] = False

        score = max(0.0, min(100.0, score))
        return StrategyResult(
            ts_code=ts_code,
            strategy_name=self.name,
            score=score,
            signal=self._signal_from_score(score),
            detail=detail
        )

    @staticmethod
    def _extract_bars(quotes: List[Dict[str, Any]]) -&gt; List[Dict[str, float]]:
        bars = []
        for q in sorted(quotes, key=lambda x: x.get("trade_date", ""), reverse=True):
            try:
                bars.append({
                    "open": float(q.get("open", 0) or 0),
                    "close": float(q.get("close", 0) or 0),
                    "high": float(q.get("high", 0) or 0),
                    "low": float(q.get("low", 0) or 0),
                    "vol": float(q.get("vol", 0) or 0),
                    "pre_close": float(q.get("pre_close", 0) or 0),
                })
            except (ValueError, TypeError):
                pass
        return bars

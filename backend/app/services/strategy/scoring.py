
from datetime import datetime
from typing import Any, Dict, List
from app.schemas.strategy import StrategyResult, TotalScore


GROUP_WEIGHTS = {
    "fundamental": 0.40,
    "technical": 0.30,
    "money_flow": 0.20,
    "sector": 0.10,
}

STRATEGY_GROUP_MAP = {
    "多因子评分": "fundamental",
    "均线策略": "technical",
    "MACD策略": "technical",
    "放量突破": "technical",
    "资金流入": "money_flow",
    "板块轮动": "sector",
}


def _score_to_grade(score: float) -&gt; str:
    if score &gt;= 90:
        return "S"
    if score &gt;= 80:
        return "A"
    if score &gt;= 70:
        return "B"
    if score &gt;= 60:
        return "C"
    return "D"


def _score_to_signal(score: float) -&gt; str:
    if score &gt;= 85:
        return "strong_buy"
    if score &gt;= 75:
        return "buy"
    if score &gt;= 60:
        return "hold"
    if score &gt;= 45:
        return "sell"
    return "strong_sell"


def _build_recommend(signal: str, group_scores: Dict[str, float]) -&gt; str:
    if signal in ("strong_buy", "buy"):
        return "多项指标共振，短线具备进攻机会，建议重点关注。"
    if signal == "hold":
        return "指标中性，趋势尚不明确，建议观望。"
    return "指标偏弱，注意风险，建议减仓或离场。"


def _build_risk(signal: str, details: List[StrategyResult]) -&gt; str:
    if signal in ("strong_buy", "buy"):
        return "追高有风险，建议控制仓位并设置止损。"
    if signal == "hold":
        return "市场波动可能加剧，建议密切跟踪资金与题材变化。"
    return "趋势走弱，若跌破关键支撑位需果断止损。"


class ScoringEngine:
    def calculate_total_score(
        self,
        ts_code: str,
        strategy_results: List[StrategyResult],
        name: str = ""
    ) -&gt; TotalScore:
        group_scores: Dict[str, float] = {k: 0.0 for k in GROUP_WEIGHTS.keys()}
        group_counts: Dict[str, int] = {k: 0 for k in GROUP_WEIGHTS.keys()}

        for result in strategy_results:
            group = STRATEGY_GROUP_MAP.get(result.strategy_name, "technical")
            group_scores[group] += result.score
            group_counts[group] += 1

        for group in group_scores:
            if group_counts[group] &gt; 0:
                group_scores[group] /= group_counts[group]

        total_score = sum(
            group_scores[g] * w for g, w in GROUP_WEIGHTS.items()
        )
        total_score = max(0.0, min(100.0, round(total_score, 2)))

        signal = _score_to_signal(total_score)

        return TotalScore(
            ts_code=ts_code,
            name=name,
            total_score=total_score,
            grade=_score_to_grade(total_score),
            group_scores=group_scores,
            strategy_details=strategy_results,
            signal=signal,
            recommend=_build_recommend(signal, group_scores),
            risk=_build_risk(signal, strategy_results),
        )

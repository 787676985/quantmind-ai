
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional
from app.schemas.strategy import StrategyResult


class BaseStrategy(ABC):
    name: str = ""
    description: str = ""
    weight: float = 0.0
    group: str = ""

    @abstractmethod
    def calculate(
        self,
        ts_code: str,
        quotes: List[Dict[str, Any]],
        fundamentals: List[Dict[str, Any]],
        money_flows: List[Dict[str, Any]]
    ) -&gt; StrategyResult:
        raise NotImplementedError

    def _signal_from_score(self, score: float) -&gt; str:
        if score &gt;= 70:
            return "buy"
        if score &gt;= 40:
            return "hold"
        return "sell"

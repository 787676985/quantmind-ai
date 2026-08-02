
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.stock import Stock
from app.models.daily_quote import DailyQuote
from app.models.fundamental import Fundamental
from app.models.money_flow import MoneyFlow
from app.schemas.strategy import StrategyResult, TotalScore
from app.services.strategy.base import BaseStrategy
from app.services.strategy.scoring import ScoringEngine


class StrategyManager:
    def __init__(self, db: Optional[Session] = None):
        self.strategies: Dict[str, BaseStrategy] = {}
        self.db: Session = db or SessionLocal()
        self.scoring_engine = ScoringEngine()

    def register(self, strategy: BaseStrategy) -&gt; None:
        self.strategies[strategy.name] = strategy
        app_logger.info(f"Strategy registered: {strategy.name}")

    def unregister(self, name: str) -&gt; None:
        if name in self.strategies:
            del self.strategies[name]
            app_logger.info(f"Strategy unregistered: {name}")

    def get_all_strategies(self) -&gt; List[Dict[str, Any]]:
        return [
            {
                "name": s.name,
                "description": s.description,
                "weight": s.weight,
                "group": s.group,
            }
            for s in self.strategies.values()
        ]

    def _fetch_data(
        self,
        ts_code: str,
        days: int = 120
    ) -&gt; Dict[str, List[Dict[str, Any]]]:
        stock = self.db.query(Stock).filter(Stock.ts_code == ts_code).first()
        name = stock.name if stock else ""

        quotes = (
            self.db.query(DailyQuote)
            .filter(DailyQuote.ts_code == ts_code)
            .order_by(DailyQuote.trade_date.desc())
            .limit(days)
            .all()
        )
        fundamentals = (
            self.db.query(Fundamental)
            .filter(Fundamental.ts_code == ts_code)
            .order_by(Fundamental.trade_date.desc())
            .limit(5)
            .all()
        )
        money_flows = (
            self.db.query(MoneyFlow)
            .filter(MoneyFlow.ts_code == ts_code)
            .order_by(MoneyFlow.trade_date.desc())
            .limit(20)
            .all()
        )

        return {
            "name": name,
            "quotes": [{k: v for k, v in q.__dict__.items() if not k.startswith("_")} for q in quotes],
            "fundamentals": [{k: v for k, v in f.__dict__.items() if not k.startswith("_")} for f in fundamentals],
            "money_flows": [{k: v for k, v in m.__dict__.items() if not k.startswith("_")} for m in money_flows],
        }

    def run_single(
        self,
        strategy_name: str,
        ts_code: str
    ) -&gt; StrategyResult:
        strategy = self.strategies.get(strategy_name)
        if not strategy:
            raise ValueError(f"Strategy not found: {strategy_name}")

        data = self._fetch_data(ts_code)
        return strategy.calculate(
            ts_code,
            data["quotes"],
            data["fundamentals"],
            data["money_flows"]
        )

    def run_all(self, ts_code: str) -&gt; TotalScore:
        data = self._fetch_data(ts_code)
        results: List[StrategyResult] = []
        for strategy in self.strategies.values():
            try:
                result = strategy.calculate(
                    ts_code,
                    data["quotes"],
                    data["fundamentals"],
                    data["money_flows"]
                )
                results.append(result)
            except Exception as e:
                app_logger.error(f"Strategy {strategy.name} failed for {ts_code}: {e}")

        return self.scoring_engine.calculate_total_score(
            ts_code, results, name=data["name"]
        )

    def run_batch(
        self,
        ts_codes: List[str]
    ) -&gt; List[TotalScore]:
        scores: List[TotalScore] = []
        for idx, ts_code in enumerate(ts_codes, 1):
            try:
                score = self.run_all(ts_code)
                scores.append(score)
                if idx % 50 == 0:
                    app_logger.info(f"[StrategyBatch] processed {idx}/{len(ts_codes)}")
            except Exception as e:
                app_logger.error(f"[StrategyBatch] failed {ts_code}: {e}")
        return scores


from typing import Dict, List
from dataclasses import dataclass, field


@dataclass
class Position:
    ts_code: str
    volume: int = 0
    avg_cost: float = 0.0


class Portfolio:
    def __init__(self, initial_capital: float = 1000000.0):
        self.initial_capital: float = initial_capital
        self.available_cash: float = initial_capital
        self.positions: Dict[str, Position] = {}
        self.trade_records: List[Dict] = []

    def buy(self, ts_code: str, price: float, volume: int, commission_rate: float = 0.0003) -&gt; bool:
        if volume &lt;= 0 or price &lt;= 0:
            return False
        amount = price * volume
        commission = amount * commission_rate
        total_cost = amount + commission
        if total_cost &gt; self.available_cash:
            return False

        position = self.positions.get(ts_code, Position(ts_code=ts_code))
        total_amount = position.avg_cost * position.volume + amount
        position.volume += volume
        position.avg_cost = total_amount / position.volume if position.volume &gt; 0 else 0
        self.positions[ts_code] = position
        self.available_cash -= total_cost
        return True

    def sell(self, ts_code: str, price: float, volume: int, commission_rate: float = 0.0003) -&gt; bool:
        position = self.positions.get(ts_code)
        if not position or position.volume &lt; volume or volume &lt;= 0 or price &lt;= 0:
            return False

        amount = price * volume
        commission = amount * commission_rate
        receive = amount - commission
        position.volume -= volume
        if position.volume == 0:
            del self.positions[ts_code]
        self.available_cash += receive
        return True

    def get_position(self, ts_code: str) -&gt; Position:
        return self.positions.get(ts_code, Position(ts_code=ts_code))

    def get_positions(self) -&gt; Dict[str, Position]:
        return self.positions.copy()

    def get_total_value(self, current_prices: Dict[str, float]) -&gt; float:
        market_value = sum(
            p.volume * current_prices.get(ts_code, 0) for ts_code, p in self.positions.items()
        )
        return self.available_cash + market_value

    def get_available_cash(self) -&gt; float:
        return self.available_cash

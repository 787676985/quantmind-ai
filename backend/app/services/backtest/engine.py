
from datetime import datetime, date
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.daily_quote import DailyQuote
from app.schemas.backtest import BacktestResult, TradeRecord
from app.schemas.strategy import StrategyResult
from app.services.backtest.portfolio import Portfolio
from app.services.strategy.base import BaseStrategy


class BacktestEngine:
    def __init__(self, db: Optional[Session] = None):
        self.db: Session = db or SessionLocal()

    def run(
        self,
        strategy: BaseStrategy,
        ts_codes: List[str],
        start_date: str,
        end_date: str,
        initial_capital: float = 1000000.0,
        commission_rate: float = 0.0003
    ) -> BacktestResult:
        app_logger.info(
            f"Backtest start: strategy={strategy.name}, "
            f"codes={ts_codes}, range={start_date}~{end_date}"
        )

        start_dt = datetime.strptime(start_date, "%Y%m%d").date()
        end_dt = datetime.strptime(end_date, "%Y%m%d").date()

        portfolio = Portfolio(initial_capital)
        trade_records: List[TradeRecord] = []
        daily_returns: List[Dict[str, Any]] = []
        previous_value = initial_capital

        calendar = self._get_trade_dates(ts_codes, start_dt, end_dt)
        current_prices: Dict[str, float] = {}

        for trade_date in calendar:
            date_str = trade_date.strftime("%Y%m%d")
            current_prices = {}
            signals: Dict[str, StrategyResult] = {}

            for ts_code in ts_codes:
                quote = self._get_quote(ts_code, trade_date)
                if quote is None:
                    continue
                current_prices[ts_code] = quote["close"]

                quotes = self._get_quotes_before(ts_code, trade_date, 120)
                result = strategy.calculate(ts_code, quotes, [], [])
                signals[ts_code] = result

            for ts_code, result in signals.items():
                price = current_prices.get(ts_code, 0)
                if price <= 0:
                    continue
                position = portfolio.get_position(ts_code)

                if result.signal == "buy" and position.volume == 0:
                    volume = int(portfolio.available_cash * 0.2 / price / 100) * 100
                    if volume > 0 and portfolio.buy(ts_code, price, volume, commission_rate):
                        trade_records.append(TradeRecord(
                            trade_date=date_str,
                            ts_code=ts_code,
                            action="buy",
                            price=price,
                            volume=volume,
                            amount=price * volume,
                            commission=price * volume * commission_rate,
                            reason=result.strategy_name
                        ))

                elif result.signal == "sell" and position.volume > 0:
                    if portfolio.sell(ts_code, price, position.volume, commission_rate):
                        trade_records.append(TradeRecord(
                            trade_date=date_str,
                            ts_code=ts_code,
                            action="sell",
                            price=price,
                            volume=position.volume,
                            amount=price * position.volume,
                            commission=price * position.volume * commission_rate,
                            reason=result.strategy_name
                        ))

            total_value = portfolio.get_total_value(current_prices)
            daily_return = (total_value - previous_value) / previous_value if previous_value else 0
            daily_returns.append({
                "date": date_str,
                "total_value": round(total_value, 2),
                "daily_return": round(daily_return * 100, 4),
            })
            previous_value = total_value

        # Ensure current_prices has values even if calendar was non-empty but last iteration had no quotes
        if not current_prices and calendar:
            for ts_code in ts_codes:
                last_quote = self._get_quote(ts_code, calendar[-1])
                if last_quote:
                    current_prices[ts_code] = last_quote["close"]

        final_capital = portfolio.get_total_value(current_prices)
        total_return = (final_capital - initial_capital) / initial_capital * 100 if initial_capital else 0
        total_trades = len(trade_records)
        completed_trades = total_trades // 2
        profit_trades = 0
        for i in range(0, len(trade_records) - 1, 2):
            buy_trade = trade_records[i]
            sell_trade = trade_records[i + 1]
            if buy_trade.action == "buy" and sell_trade.action == "sell":
                if sell_trade.amount > buy_trade.amount:
                    profit_trades += 1
            elif buy_trade.action == "sell" and sell_trade.action == "buy":
                if buy_trade.amount > sell_trade.amount:
                    profit_trades += 1
        loss_trades = completed_trades - profit_trades if completed_trades > 0 else 0
        win_rate = profit_trades / (profit_trades + loss_trades) * 100 if (profit_trades + loss_trades) > 0 else 0
        max_drawdown = self._calc_max_drawdown(daily_returns)
        days = max(1, len(calendar))
        annual_return = ((1 + total_return / 100) ** (252 / days) - 1) * 100 if days > 0 else 0

        app_logger.info(f"Backtest finished: return={total_return:.2f}%, trades={total_trades}")

        return BacktestResult(
            strategy_name=strategy.name,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            final_capital=round(final_capital, 2),
            total_return=round(total_return, 2),
            annual_return=round(annual_return, 2),
            max_drawdown=round(max_drawdown, 2),
            win_rate=round(win_rate, 2),
            total_trades=total_trades,
            profit_trades=profit_trades,
            loss_trades=loss_trades,
            daily_returns=daily_returns,
            trade_records=trade_records,
        )

    def _get_trade_dates(
        self,
        ts_codes: List[str],
        start_dt: date,
        end_dt: date
    ) -> List[date]:
        if not ts_codes:
            return []
        dates = (
            self.db.query(DailyQuote.trade_date)
            .filter(DailyQuote.ts_code == ts_codes[0])
            .filter(DailyQuote.trade_date >= start_dt)
            .filter(DailyQuote.trade_date <= end_dt)
            .distinct()
            .order_by(DailyQuote.trade_date.asc())
            .all()
        )
        return [d[0] for d in dates]

    def _get_quote(self, ts_code: str, trade_date: date) -> Optional[Dict[str, Any]]:
        row = (
            self.db.query(DailyQuote)
            .filter(DailyQuote.ts_code == ts_code)
            .filter(DailyQuote.trade_date == trade_date)
            .first()
        )
        if not row:
            return None
        return {
            "open": row.open,
            "close": row.close,
            "high": row.high,
            "low": row.low,
            "vol": row.vol,
            "pre_close": row.pre_close,
        }

    def _get_quotes_before(
        self,
        ts_code: str,
        trade_date: date,
        limit: int
    ) -> List[Dict[str, Any]]:
        rows = (
            self.db.query(DailyQuote)
            .filter(DailyQuote.ts_code == ts_code)
            .filter(DailyQuote.trade_date <= trade_date)
            .order_by(DailyQuote.trade_date.desc())
            .limit(limit)
            .all()
        )
        result = []
        for r in rows:
            d = r.__dict__.copy()
            d.pop("_sa_instance_state", None)
            result.append(d)
        return result

    @staticmethod
    def _calc_max_drawdown(daily_returns: List[Dict[str, Any]]) -> float:
        max_dd = 0.0
        peak = 1.0
        for item in daily_returns:
            value = item.get("total_value", 0)
            if value <= 0:
                continue
            if value > peak:
                peak = value
            dd = (peak - value) / peak
            if dd > max_dd:
                max_dd = dd
        return max_dd * 100


from sqlalchemy.orm import Session
from app.services.strategy.manager import StrategyManager
from app.services.strategy.strategies.multi_factor import MultiFactorStrategy
from app.services.strategy.strategies.ma_strategy import MAStrategy
from app.services.strategy.strategies.macd_strategy import MACDStrategy
from app.services.strategy.strategies.volume_breakout import VolumeBreakoutStrategy
from app.services.strategy.strategies.money_flow_strategy import MoneyFlowStrategy
from app.services.strategy.strategies.sector_rotation import SectorRotationStrategy


def create_strategy_manager(db: Session = None) -> StrategyManager:
    manager = StrategyManager(db=db)
    manager.register(MultiFactorStrategy())
    manager.register(MAStrategy())
    manager.register(MACDStrategy())
    manager.register(VolumeBreakoutStrategy())
    manager.register(MoneyFlowStrategy())
    manager.register(SectorRotationStrategy())
    return manager

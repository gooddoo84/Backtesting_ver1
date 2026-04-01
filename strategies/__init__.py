from __future__ import annotations

# Design Ref: §4.3 — 전략 레지스트리. 전략 ID → 인스턴스 매핑.
from strategies.base import Strategy
from strategies.breakout_trend import BreakoutTrendStrategy
from strategies.dca_monthly import DCAMonthlyStrategy
from strategies.dca_weekly import DCAWeeklyStrategy
from strategies.dip_buying import DipBuyingStrategy
from strategies.donchian_trend import DonchianTrendStrategy
from strategies.lump_sum import LumpSumStrategy
from strategies.momentum import MomentumStrategy
from strategies.value_averaging import ValueAveragingStrategy

STRATEGY_REGISTRY: dict[str, Strategy] = {
    "dca_weekly": DCAWeeklyStrategy(),
    "dca_monthly": DCAMonthlyStrategy(),
    "lump_sum": LumpSumStrategy(),
    "dip_buying": DipBuyingStrategy(),
    "momentum": MomentumStrategy(),
    "value_avg": ValueAveragingStrategy(),
    "breakout_trend": BreakoutTrendStrategy(),
    "donchian_trend": DonchianTrendStrategy(),
}


def get_strategy(strategy_id: str) -> Strategy:
    """전략 ID로 Strategy 인스턴스 반환."""
    if strategy_id not in STRATEGY_REGISTRY:
        raise KeyError(f"Unknown strategy: {strategy_id}")
    return STRATEGY_REGISTRY[strategy_id]


def get_all_strategies() -> dict[str, Strategy]:
    """전체 전략 목록 반환."""
    return STRATEGY_REGISTRY

from __future__ import annotations

# Design Ref: §4.5 — 포트폴리오 상태 추적

from dataclasses import dataclass, field
from datetime import date


@dataclass
class PortfolioSnapshot:
    """일별 포트폴리오 스냅샷"""
    date: date
    total_shares: float
    total_invested: float
    current_value: float
    cumulative_return: float    # (%)


@dataclass
class BacktestResult:
    """백테스트 결과"""
    strategy_id: str
    strategy_name: str
    snapshots: list[PortfolioSnapshot] = field(default_factory=list)
    total_invested: float = 0.0
    final_value: float = 0.0
    cumulative_return: float = 0.0      # (%)
    cagr: float = 0.0                   # (%)
    mdd: float = 0.0                    # (%)
    trade_count: int = 0


class Portfolio:
    """포트폴리오 상태 추적"""

    def __init__(self) -> None:
        self.total_shares: float = 0.0
        self.total_invested: float = 0.0
        self.trade_count: int = 0

    def buy(self, amount: float, price: float) -> None:
        """매수 실행: shares += amount / price"""
        if price <= 0:
            return
        shares = amount / price
        self.total_shares += shares
        self.total_invested += amount
        self.trade_count += 1

    def get_value(self, price: float) -> float:
        """현재 평가금 = total_shares × price"""
        return self.total_shares * price

    def get_cumulative_return(self, price: float) -> float:
        """누적 수익률 (%). 투자금 0이면 0.0 반환."""
        if self.total_invested == 0:
            return 0.0
        current_value = self.get_value(price)
        return (current_value - self.total_invested) / self.total_invested * 100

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
        self.total_invested: float = 0.0       # 현재 보유 포지션의 원가
        self.cumulative_invested: float = 0.0  # 역대 총 투입금 (매도해도 안 줄어듦)
        self.trade_count: int = 0
        self.cash: float = 0.0  # 매도 시 회수한 현금

    def buy(self, amount: float, price: float) -> None:
        """매수 실행: shares += amount / price"""
        if price <= 0:
            return
        shares = amount / price
        self.total_shares += shares
        self.total_invested += amount
        self.cumulative_invested += amount
        self.trade_count += 1

    def sell(self, ratio: float, price: float) -> float:
        """
        보유 주식의 일정 비율을 매도한다.

        Args:
            ratio: 청산 비율 (0.0~1.0). 1.0이면 전량 매도.
            price: 매도 가격

        Returns:
            매도 금액 (원)
        """
        if self.total_shares <= 0 or price <= 0:
            return 0.0
        shares_to_sell = self.total_shares * min(ratio, 1.0)
        sell_value = shares_to_sell * price
        # 투자금 비례 차감
        cost_basis = (shares_to_sell / self.total_shares) * self.total_invested if self.total_shares > 0 else 0
        self.total_shares -= shares_to_sell
        self.total_invested -= cost_basis
        self.cash += sell_value  # 매도 대금을 현금으로 보유
        self.trade_count += 1
        return sell_value

    def get_value(self, price: float) -> float:
        """현재 총 자산 = 보유 주식 평가금 + 현금"""
        return self.total_shares * price + self.cash

    def get_cumulative_return(self, price: float) -> float:
        """누적 수익률 (%). 총 투입금 기준."""
        if self.cumulative_invested == 0:
            return 0.0
        current_value = self.get_value(price)
        return (current_value - self.cumulative_invested) / self.cumulative_invested * 100

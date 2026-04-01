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
    """포트폴리오 상태 추적 (롱 + 숏 지원)"""

    def __init__(self) -> None:
        # 롱 포지션
        self.total_shares: float = 0.0
        self.total_invested: float = 0.0       # 현재 롱 포지션 원가
        self.cumulative_invested: float = 0.0  # 역대 총 투입금
        self.trade_count: int = 0
        self.cash: float = 0.0                 # 매매 실현 현금

        # 숏 포지션 (인버스)
        self.short_shares: float = 0.0         # 숏 보유 수량
        self.short_notional: float = 0.0       # 숏 투입 원금

    def buy(self, amount: float, price: float) -> None:
        """롱 매수: shares += amount / price"""
        if price <= 0:
            return
        shares = amount / price
        self.total_shares += shares
        self.total_invested += amount
        self.cumulative_invested += amount
        self.trade_count += 1

    def sell(self, ratio: float, price: float) -> float:
        """롱 매도: 보유 주식의 비율만큼 청산."""
        if self.total_shares <= 0 or price <= 0:
            return 0.0
        shares_to_sell = self.total_shares * min(ratio, 1.0)
        sell_value = shares_to_sell * price
        cost_basis = (shares_to_sell / self.total_shares) * self.total_invested if self.total_shares > 0 else 0
        self.total_shares -= shares_to_sell
        self.total_invested -= cost_basis
        self.cash += sell_value
        self.trade_count += 1
        return sell_value

    def enter_short(self, amount: float, price: float) -> None:
        """
        숏 진입 (인버스 베팅).
        투자금(amount)을 걸고, 가격이 하락하면 수익.
        수익률 = (진입가 - 현재가) / 진입가
        """
        if price <= 0:
            return
        shares = amount / price
        self.short_shares += shares
        self.short_notional += amount
        self.cumulative_invested += amount
        self.trade_count += 1

    def exit_short(self, ratio: float, price: float) -> float:
        """
        숏 청산. 비율만큼 커버.
        P&L = (진입가 - 청산가) * shares = 진입원금 - 청산시 가치
        """
        if self.short_shares <= 0 or price <= 0:
            return 0.0
        shares_to_cover = self.short_shares * min(ratio, 1.0)
        cover_cost = shares_to_cover * price  # 현재 가격으로 되사는 비용
        entry_basis = (shares_to_cover / self.short_shares) * self.short_notional
        # P&L: 진입 원금 - 커버 비용 (가격 하락 시 양수)
        pnl = entry_basis - cover_cost
        self.short_shares -= shares_to_cover
        self.short_notional -= entry_basis
        self.cash += entry_basis + pnl  # 원금 + 손익 반환
        self.trade_count += 1
        return entry_basis + pnl

    def get_value(self, price: float) -> float:
        """
        현재 총 자산.
        = 롱 주식 평가 + 현금 + 숏 미실현 가치
        숏 미실현: 투입원금 + (투입원금 - 현재가치) = 2*투입원금 - 숏수량*현재가
        """
        long_value = self.total_shares * price
        # 숏: 가격 하락 시 수익
        short_current_cost = self.short_shares * price
        short_unrealized_value = self.short_notional + (self.short_notional - short_current_cost)
        # = 2 * short_notional - short_shares * price
        # 가격 하락 → short_current_cost 감소 → 가치 증가 ✓
        if short_unrealized_value < 0:
            short_unrealized_value = 0  # 숏은 최대 -100% (원금 소진)
        return long_value + self.cash + short_unrealized_value

    def get_cumulative_return(self, price: float) -> float:
        """누적 수익률 (%). 총 투입금 기준."""
        if self.cumulative_invested == 0:
            return 0.0
        current_value = self.get_value(price)
        return (current_value - self.cumulative_invested) / self.cumulative_invested * 100

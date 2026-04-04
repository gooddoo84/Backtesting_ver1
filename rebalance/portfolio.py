from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass
class AssetPosition:
    """개별 자산 보유 상태."""
    ticker: str
    name: str
    shares: float = 0.0
    avg_price: float = 0.0       # 평균 매수 단가
    total_cost: float = 0.0      # 총 매수 원가

    @property
    def is_empty(self) -> bool:
        return self.shares <= 0

    def value(self, price: float) -> float:
        return self.shares * price


@dataclass
class DailySnapshot:
    """일별 포트폴리오 스냅샷."""
    date: date
    stock_value: float           # 주식 평가금액 (거래통화 기준)
    bond_value: float            # 채권 평가금액 (거래통화 기준)
    cash: float                  # 현금 잔액 (거래통화 기준)
    total_value: float           # 총 평가금액 (거래통화 기준)
    total_value_krw: float       # 총 평가금액 (원화 기준)
    stock_weight: float          # 주식 비중 (0~1)
    bond_weight: float           # 채권 비중 (0~1)
    fx_rate: float               # 당일 USD/KRW 환율 (KR 조합은 1.0)
    stock_shares: float          # 주식 보유 수량
    bond_shares: float           # 채권 보유 수량
    cumul_fee: float             # 누적 수수료 (거래통화 기준)
    cumul_fx_cost: float         # 누적 환전 비용 (KRW)
    rebalanced: bool = False     # 이 날 리밸런싱 발생 여부
    cumul_return_pct: float = 0.0  # 누적 수익률 (%)
    # USD 기준 성과 (미국 조합 전용)
    total_value_usd: float = 0.0
    cumul_return_usd_pct: float = 0.0


@dataclass
class WeightLog:
    """비중 변동 로그 (정수% 단위 변동 시 기록)."""
    date: date
    stock_value: float
    bond_value: float
    total_value: float
    stock_weight_pct: int        # 정수% (예: 55)
    bond_weight_pct: int
    fx_rate: float
    stock_shares: float
    bond_shares: float
    cash: float
    cumul_fee: float
    cumul_fx_cost: float


@dataclass
class RebalanceLog:
    """리밸런싱 발생 로그."""
    date: date
    weight_before: tuple[float, float]   # (주식%, 채권%) 직전
    weight_after: tuple[float, float]    # (주식%, 채권%) 직후
    sell_asset: str                      # 매도 자산명
    sell_shares: float
    sell_amount: float
    buy_asset: str                       # 매수 자산명
    buy_shares: float
    buy_amount: float
    fee: float                           # 이번 리밸런싱 총 수수료
    fx_note: str                         # "달러 내 재배분" / "원화 내 재배분"


@dataclass
class RebalanceResult:
    """리밸런싱 백테스트 전체 결과."""
    preset_name: str
    market: str
    currency: str
    initial_krw: float
    initial_usd: float = 0.0
    initial_fx_rate: float = 0.0
    initial_fx_cost: float = 0.0

    snapshots: list[DailySnapshot] = field(default_factory=list)
    weight_logs: list[WeightLog] = field(default_factory=list)
    rebalance_logs: list[RebalanceLog] = field(default_factory=list)

    # 요약 지표
    final_value_krw: float = 0.0
    total_return_pct: float = 0.0
    cagr_pct: float = 0.0
    mdd_pct: float = 0.0
    rebalance_count: int = 0
    total_fee: float = 0.0           # 거래통화 기준
    total_fee_krw: float = 0.0
    total_fx_cost_krw: float = 0.0

    # 미국 조합 전용
    final_value_usd: float = 0.0
    total_return_usd_pct: float = 0.0
    cagr_usd_pct: float = 0.0
    mdd_usd_pct: float = 0.0
    fx_effect_krw: float = 0.0       # 환율 효과 손익


class RebalancePortfolio:
    """2자산 포트폴리오 상태 추적. 리스트 기반으로 N자산 확장 가능."""

    def __init__(self, assets: list[AssetPosition], currency: str) -> None:
        self.assets = assets
        self.currency = currency        # "USD" | "KRW"
        self.cash: float = 0.0          # 거래통화 기준 현금
        self.cumul_fee: float = 0.0     # 거래통화 기준 누적 수수료
        self.cumul_fx_cost: float = 0.0 # KRW 기준 누적 환전 비용
        self.trade_count: int = 0

    def buy(self, idx: int, price: float, amount: float, fee_rate: float) -> float:
        """
        자산을 매수한다. amount는 거래통화 기준 투입금.
        수수료를 차감한 뒤 실제 매수 가능 금액으로 체결.
        Returns: 실제 매수 수량
        """
        if price <= 0 or amount <= 0:
            return 0.0
        fee = amount * fee_rate
        net_amount = amount - fee
        shares = net_amount / price

        asset = self.assets[idx]
        # 평균 매수 단가 갱신
        old_cost = asset.total_cost
        asset.total_cost += net_amount
        asset.shares += shares
        if asset.shares > 0:
            asset.avg_price = asset.total_cost / asset.shares

        self.cumul_fee += fee
        self.trade_count += 1
        return shares

    def sell(self, idx: int, price: float, shares: float, fee_rate: float) -> float:
        """
        자산을 매도한다. 지정 수량만큼 매도.
        Returns: 수수료 차감 후 실제 수령 금액 (거래통화)
        """
        asset = self.assets[idx]
        if asset.shares <= 0 or price <= 0 or shares <= 0:
            return 0.0

        actual_shares = min(shares, asset.shares)
        gross = actual_shares * price
        fee = gross * fee_rate
        net = gross - fee

        # 원가 비례 차감
        cost_ratio = actual_shares / asset.shares if asset.shares > 0 else 0
        asset.total_cost -= asset.total_cost * cost_ratio
        asset.shares -= actual_shares
        if asset.shares > 1e-10:
            asset.avg_price = asset.total_cost / asset.shares
        else:
            asset.shares = 0.0
            asset.avg_price = 0.0
            asset.total_cost = 0.0

        self.cumul_fee += fee
        self.trade_count += 1
        return net

    def get_values(self, prices: list[float]) -> list[float]:
        """각 자산의 현재 평가금액 리스트."""
        return [a.value(p) for a, p in zip(self.assets, prices)]

    def get_total_value(self, prices: list[float]) -> float:
        """현금 포함 총 평가금액 (거래통화 기준)."""
        return sum(self.get_values(prices)) + self.cash

    def get_weights(self, prices: list[float]) -> list[float]:
        """각 자산의 비중 (0~1). 현금 제외, 자산 간 비중."""
        values = self.get_values(prices)
        total_asset = sum(values)
        if total_asset <= 0:
            return [0.0] * len(self.assets)
        return [v / total_asset for v in values]

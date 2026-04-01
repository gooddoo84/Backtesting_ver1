from __future__ import annotations

# Design Ref: §4.6 — 성과 지표 계산 (CAGR, MDD)
# Plan SC: 요약 지표 테이블 (총 투자금, 평가금액, 수익률, CAGR, MDD, 매수 횟수)

from engine.portfolio import BacktestResult, PortfolioSnapshot


def calculate_cagr(
    total_invested: float,
    final_value: float,
    years: float,
) -> float:
    """
    CAGR = (final / initial)^(1/years) - 1

    투자금이 0이거나 기간이 0이면 0.0 반환.
    """
    if total_invested <= 0 or final_value <= 0 or years <= 0:
        return 0.0
    return ((final_value / total_invested) ** (1 / years) - 1) * 100


def calculate_mdd(snapshots: list[PortfolioSnapshot]) -> float:
    """
    MDD = max((peak - trough) / peak × 100)

    평가금 기준으로 최대 낙폭을 계산한다.
    """
    if not snapshots:
        return 0.0

    peak_value = 0.0
    max_drawdown = 0.0

    for snap in snapshots:
        if snap.current_value > peak_value:
            peak_value = snap.current_value

        if peak_value > 0:
            drawdown = (peak_value - snap.current_value) / peak_value * 100
            if drawdown > max_drawdown:
                max_drawdown = drawdown

    return max_drawdown


def calculate_years(snapshots: list[PortfolioSnapshot]) -> float:
    """스냅샷의 첫날과 마지막 날 사이 연수 계산."""
    if len(snapshots) < 2:
        return 0.0
    days = (snapshots[-1].date - snapshots[0].date).days
    return days / 365.25

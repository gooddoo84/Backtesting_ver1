from __future__ import annotations

# Design Ref: §4.4 — 백테스트 실행 엔진
# Plan SC: 6가지 전략 모두 독립적으로 백테스트 실행 가능

import pandas as pd

from engine.metrics import calculate_cagr, calculate_mdd, calculate_years
from engine.portfolio import BacktestResult, Portfolio, PortfolioSnapshot
from strategies import get_strategy
from strategies.base import Strategy, TradeAction


def run_backtest(
    strategy: Strategy,
    prices: pd.DataFrame,
    investment_amount: float,
    trading_days: pd.DatetimeIndex,
    **strategy_params,
) -> BacktestResult:
    """
    단일 전략 백테스트를 실행한다.

    1. strategy.generate_signals() → 매수 시점 목록 생성
    2. 각 매수 시점에서 Portfolio에 매수 기록
    3. 전 기간 일별 PortfolioSnapshot 생성
    4. 성과 지표 계산
    5. BacktestResult 반환
    """
    # 매수 신호 생성
    signals = strategy.generate_signals(
        prices, investment_amount, trading_days, **strategy_params
    )

    # 매매일 → 신호 리스트 (여러 액션이 같은 날 발생 가능)
    signal_by_date: dict = {}
    for sig in signals:
        ts = pd.Timestamp(sig.date)
        if ts not in signal_by_date:
            signal_by_date[ts] = []
        signal_by_date[ts].append(sig)

    # 포트폴리오 시뮬레이션
    portfolio = Portfolio()
    close = prices["Close"]
    snapshots: list[PortfolioSnapshot] = []

    for dt in trading_days:
        price = close.loc[dt]

        if dt in signal_by_date:
            for sig in signal_by_date[dt]:
                if sig.action == TradeAction.SELL:
                    portfolio.sell(sig.amount, price)
                elif sig.action == TradeAction.SHORT_EXIT:
                    portfolio.exit_short(sig.amount, price)
                elif sig.action == TradeAction.SHORT_ENTRY:
                    portfolio.enter_short(sig.amount, price)
                elif sig.action == TradeAction.BUY:
                    portfolio.buy(sig.amount, price)

        # 일별 스냅샷 기록
        snapshots.append(PortfolioSnapshot(
            date=dt.date(),
            total_shares=portfolio.total_shares,
            total_invested=portfolio.total_invested,
            current_value=portfolio.get_value(price),
            cumulative_return=portfolio.get_cumulative_return(price),
        ))

    # 성과 지표 계산
    years = calculate_years(snapshots)
    final_value = snapshots[-1].current_value if snapshots else 0.0
    total_invested = portfolio.cumulative_invested  # 역대 총 투입금 기준

    return BacktestResult(
        strategy_id=strategy.strategy_id,
        strategy_name=strategy.name,
        snapshots=snapshots,
        total_invested=total_invested,
        final_value=final_value,
        cumulative_return=portfolio.get_cumulative_return(
            close.iloc[-1]
        ) if total_invested > 0 else 0.0,
        cagr=calculate_cagr(total_invested, final_value, years),
        mdd=calculate_mdd(snapshots),
        trade_count=portfolio.trade_count,
    )


def run_multiple_backtests(
    strategy_ids: list[str],
    prices: pd.DataFrame,
    investment_amount: float,
    trading_days: pd.DatetimeIndex,
    **strategy_params,
) -> list[BacktestResult]:
    """여러 전략을 순차 실행하여 결과 리스트 반환."""
    results = []
    for sid in strategy_ids:
        strategy = get_strategy(sid)
        result = run_backtest(
            strategy, prices, investment_amount, trading_days, **strategy_params
        )
        results.append(result)
    return results

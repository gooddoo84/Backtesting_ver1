from __future__ import annotations

# 활성 매매 전략 성과 분석 모듈
# 개별 매매의 승/패, 수익률, R배수 등을 분석

from dataclasses import dataclass

import pandas as pd

from strategies.base import TradeAction, TradeSignal


@dataclass
class TradeRecord:
    """개별 매매 기록"""
    entry_date: str
    exit_date: str
    direction: str          # "롱" or "숏"
    entry_price: float
    exit_price: float
    investment: float       # 투자금
    pnl: float              # 손익 (원)
    return_pct: float       # 수익률 (%)
    holding_days: int       # 보유 기간 (거래일)


@dataclass
class TradeStats:
    """매매 통계"""
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float             # (%)
    avg_win: float              # 평균 수익 (원)
    avg_loss: float             # 평균 손실 (원)
    avg_win_pct: float          # 평균 수익률 (%)
    avg_loss_pct: float         # 평균 손실률 (%)
    profit_factor: float        # 총이익/총손실
    largest_win: float          # 최대 수익 (원)
    largest_loss: float         # 최대 손실 (원)
    avg_holding_days: float     # 평균 보유 기간
    long_trades: int
    short_trades: int
    expectancy: float           # 기대값 (원) = 승률*평균수익 - 패률*평균손실


def extract_trades(
    signals: list[TradeSignal],
    prices: pd.DataFrame,
) -> list[TradeRecord]:
    """
    신호 목록에서 개별 매매 기록을 추출한다.
    진입-청산 쌍을 매칭하여 TradeRecord 생성.
    """
    close = prices["Close"]
    trades: list[TradeRecord] = []

    entry_signal = None
    direction = None

    for sig in signals:
        ts = pd.Timestamp(sig.date)

        if sig.action == TradeAction.BUY and entry_signal is None:
            entry_signal = sig
            direction = "롱"

        elif sig.action == TradeAction.SHORT_ENTRY and entry_signal is None:
            entry_signal = sig
            direction = "숏"

        elif sig.action in (TradeAction.SELL, TradeAction.SHORT_EXIT) and entry_signal is not None:
            entry_ts = pd.Timestamp(entry_signal.date)
            exit_ts = ts

            # 가격 조회
            entry_price = close.loc[entry_ts] if entry_ts in close.index else 0
            exit_price = close.loc[exit_ts] if exit_ts in close.index else 0

            if entry_price <= 0 or exit_price <= 0:
                entry_signal = None
                direction = None
                continue

            investment = entry_signal.amount

            # P&L 계산
            if direction == "롱":
                pnl = (exit_price - entry_price) / entry_price * investment
                return_pct = (exit_price - entry_price) / entry_price * 100
            else:  # 숏
                pnl = (entry_price - exit_price) / entry_price * investment
                return_pct = (entry_price - exit_price) / entry_price * 100

            # 보유 기간
            mask = (close.index >= entry_ts) & (close.index <= exit_ts)
            holding_days = mask.sum()

            trades.append(TradeRecord(
                entry_date=str(entry_signal.date),
                exit_date=str(sig.date),
                direction=direction,
                entry_price=float(entry_price),
                exit_price=float(exit_price),
                investment=investment,
                pnl=pnl,
                return_pct=return_pct,
                holding_days=holding_days,
            ))

            entry_signal = None
            direction = None

    return trades


def calculate_trade_stats(trades: list[TradeRecord]) -> TradeStats:
    """매매 기록에서 통계를 계산한다."""
    if not trades:
        return TradeStats(
            total_trades=0, winning_trades=0, losing_trades=0,
            win_rate=0, avg_win=0, avg_loss=0, avg_win_pct=0, avg_loss_pct=0,
            profit_factor=0, largest_win=0, largest_loss=0,
            avg_holding_days=0, long_trades=0, short_trades=0, expectancy=0,
        )

    winners = [t for t in trades if t.pnl > 0]
    losers = [t for t in trades if t.pnl <= 0]
    longs = [t for t in trades if t.direction == "롱"]
    shorts = [t for t in trades if t.direction == "숏"]

    total = len(trades)
    n_win = len(winners)
    n_lose = len(losers)
    win_rate = n_win / total * 100 if total > 0 else 0

    avg_win = sum(t.pnl for t in winners) / n_win if n_win > 0 else 0
    avg_loss = sum(t.pnl for t in losers) / n_lose if n_lose > 0 else 0
    avg_win_pct = sum(t.return_pct for t in winners) / n_win if n_win > 0 else 0
    avg_loss_pct = sum(t.return_pct for t in losers) / n_lose if n_lose > 0 else 0

    total_profit = sum(t.pnl for t in winners)
    total_loss = abs(sum(t.pnl for t in losers))
    profit_factor = total_profit / total_loss if total_loss > 0 else float("inf")

    largest_win = max((t.pnl for t in trades), default=0)
    largest_loss = min((t.pnl for t in trades), default=0)

    avg_holding = sum(t.holding_days for t in trades) / total if total > 0 else 0

    expectancy = (win_rate / 100 * avg_win) + ((1 - win_rate / 100) * avg_loss)

    return TradeStats(
        total_trades=total,
        winning_trades=n_win,
        losing_trades=n_lose,
        win_rate=win_rate,
        avg_win=avg_win,
        avg_loss=avg_loss,
        avg_win_pct=avg_win_pct,
        avg_loss_pct=avg_loss_pct,
        profit_factor=profit_factor,
        largest_win=largest_win,
        largest_loss=largest_loss,
        avg_holding_days=avg_holding,
        long_trades=len(longs),
        short_trades=len(shorts),
        expectancy=expectancy,
    )

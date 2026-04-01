from __future__ import annotations

# Design Ref: §4.3 — 매월 말 (목표가치 - 현재가치)만큼 추가 매수

import pandas as pd

from strategies.base import Strategy, TradeSignal
from utils.trading_days import get_month_end_trading_days


class ValueAveragingStrategy(Strategy):
    """가치평균 전략 (Value Averaging)"""

    name = "가치평균 (Value Averaging)"
    strategy_id = "value_avg"
    description = "포트폴리오 목표 가치를 설정하고, 부족분만큼 매수하여 성장 속도를 조절하는 전략입니다."

    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        close = prices["Close"]
        month_ends = get_month_end_trading_days(trading_days)

        signals: list[TradeSignal] = []
        total_shares = 0.0
        month_count = 0

        for dt in month_ends:
            if dt not in close.index:
                continue
            month_count += 1
            price = close.loc[dt]

            # 목표 가치 = 투자금 × 경과 월수
            target_value = investment_amount * month_count
            current_value = total_shares * price

            # 부족분만큼 매수 (초과 시 매수하지 않음 — v1에서는 매도 없음)
            needed = target_value - current_value
            if needed > 0:
                shares_to_buy = needed / price
                total_shares += shares_to_buy
                signals.append(TradeSignal(date=dt.date(), amount=needed))

        return signals

from __future__ import annotations

# Design Ref: §4.3 — 최근 고점 대비 threshold% 이상 하락 시 매수

import pandas as pd

from config.settings import DEFAULT_DIP_THRESHOLD
from strategies.base import Strategy, TradeSignal


class DipBuyingStrategy(Strategy):
    """하락 시 추가 매수 (Dip Buying)"""

    name = "하락 시 추가 매수 (Dip Buying)"
    strategy_id = "dip_buying"
    description = "시장이 최근 고점 대비 일정 수준(기본 -5%) 하락했을 때 매수하는 전략입니다."

    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        threshold: float = params.get("dip_threshold", DEFAULT_DIP_THRESHOLD)
        close = prices["Close"]

        signals: list[TradeSignal] = []
        peak = close.iloc[0]

        for dt in trading_days:
            price = close.loc[dt]
            # 고점 갱신
            if price > peak:
                peak = price

            # 고점 대비 하락률 계산
            drawdown = (price - peak) / peak
            if drawdown <= threshold:
                signals.append(TradeSignal(date=dt.date(), amount=investment_amount))
                # 매수 후 고점 리셋 (현재가 기준)
                peak = price

        return signals

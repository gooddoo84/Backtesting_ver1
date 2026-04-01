from __future__ import annotations

# Design Ref: §4.3 — 종가 > 단기 MA이고 단기 MA > 장기 MA일 때 월 1회 매수

import pandas as pd

from config.settings import DEFAULT_MA_LONG, DEFAULT_MA_SHORT
from strategies.base import Strategy, TradeSignal
from utils.trading_days import get_month_end_trading_days


class MomentumStrategy(Strategy):
    """이동평균 모멘텀 (Momentum)"""

    name = "이동평균 모멘텀 (Momentum)"
    strategy_id = "momentum"
    description = "주가가 이동평균선(기본 50일) 위에 있을 때만 매수하는 추세 추종 전략입니다."

    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        ma_short: int = params.get("ma_short", DEFAULT_MA_SHORT)
        ma_long: int = params.get("ma_long", DEFAULT_MA_LONG)

        close = prices["Close"]
        short_ma = close.rolling(window=ma_short).mean()
        long_ma = close.rolling(window=ma_long).mean()

        # 월말 거래일 기준으로 모멘텀 조건 판단
        month_ends = get_month_end_trading_days(trading_days)
        signals: list[TradeSignal] = []

        for dt in month_ends:
            if dt not in close.index:
                continue
            price = close.loc[dt]
            s_ma = short_ma.loc[dt]
            l_ma = long_ma.loc[dt]

            # NaN 체크 (MA 계산 초기 구간)
            if pd.isna(s_ma) or pd.isna(l_ma):
                continue

            # 모멘텀 조건: 종가 > 단기MA > 장기MA
            if price > s_ma > l_ma:
                signals.append(TradeSignal(date=dt.date(), amount=investment_amount))

        return signals

from __future__ import annotations

# Design Ref: §4.3 — 매주 월요일(weekday==0)인 거래일에 매수

import pandas as pd

from strategies.base import Strategy, TradeSignal
from utils.trading_days import get_weekly_trading_days


class DCAWeeklyStrategy(Strategy):
    """매주 월요일 정액 적립 (DCA Weekly)"""

    name = "매주 월요일 매수 (DCA Weekly)"
    strategy_id = "dca_weekly"
    description = "가격과 상관없이 매주 월요일에 같은 금액을 투자하는 방식입니다."

    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        buy_days = get_weekly_trading_days(trading_days, weekday=0)
        return [
            TradeSignal(date=d.date(), amount=investment_amount)
            for d in buy_days
        ]

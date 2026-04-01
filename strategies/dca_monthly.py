from __future__ import annotations

# Design Ref: §4.3 — 매월 마지막 거래일에 매수

import pandas as pd

from strategies.base import Strategy, TradeSignal
from utils.trading_days import get_month_end_trading_days


class DCAMonthlyStrategy(Strategy):
    """매월 말일 정액 적립 (DCA Monthly)"""

    name = "매월 말일 매수 (DCA Monthly)"
    strategy_id = "dca_monthly"
    description = "매달 마지막 거래일에 정해진 금액을 투자하는 방식입니다."

    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        buy_days = get_month_end_trading_days(trading_days)
        return [
            TradeSignal(date=d.date(), amount=investment_amount)
            for d in buy_days
        ]

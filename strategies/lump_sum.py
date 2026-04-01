from __future__ import annotations

# Design Ref: §4.3 — 매년 첫 거래일에 연간 투자금(월투자금x12) 일괄 매수

import pandas as pd

from strategies.base import Strategy, TradeSignal
from utils.trading_days import get_year_start_trading_days


class LumpSumStrategy(Strategy):
    """연 1회 일괄 투자 (Lump Sum)"""

    name = "연 1회 일괄 투자 (Lump Sum)"
    strategy_id = "lump_sum"
    description = "매년 첫 거래일에 1년치 투자금을 한 번에 투자하는 방식입니다."

    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        buy_days = get_year_start_trading_days(trading_days)
        # 월 투자금 × 12 = 연간 투자금
        annual_amount = investment_amount * 12
        return [
            TradeSignal(date=d.date(), amount=annual_amount)
            for d in buy_days
        ]

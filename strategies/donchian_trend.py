from __future__ import annotations

# Trend-Following Donchian Channel 전략
# Donchian 18, 5이평, 20이평 기반 추세 추종
# 상승 추세: 현재 20MA > 이전 20MA → 5MA 아래 시가에서 매수
# 하락 추세: 현재 20MA < 이전 20MA → 5MA 위 시가에서 매도 (인버스)
# 손익비 2:1, 주기/이평 변경 가능

import pandas as pd

from strategies.base import Strategy, TradeAction, TradeSignal


class DonchianTrendStrategy(Strategy):
    """돈치안 채널 추세추종 (Donchian Trend Following)"""

    name = "돈치안 채널 추세추종 (Donchian Trend)"
    strategy_id = "donchian_trend"
    description = (
        "Donchian 채널 + 이동평균 기반 추세추종. "
        "20MA 상승 시 5MA 아래에서 매수, 하락 시 5MA 위에서 매도(인버스). "
        "손익비 2:1. 채널/이평 기간 변경 가능."
    )

    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        donchian_period: int = params.get("dc_period", 18)
        ma_fast: int = params.get("dc_ma_fast", 5)
        ma_slow: int = params.get("dc_ma_slow", 20)
        rr_ratio: float = params.get("dc_rr_ratio", 2.0)

        close = prices["Close"]
        high = prices["High"]
        low = prices["Low"]
        open_price = prices["Open"]

        # 지표 계산
        fast_ma = close.rolling(window=ma_fast).mean()
        slow_ma = close.rolling(window=ma_slow).mean()
        donchian_upper = high.rolling(window=donchian_period).max()
        donchian_lower = low.rolling(window=donchian_period).min()

        # ATR for stop loss
        tr = pd.concat([
            high - low,
            (high - close.shift(1)).abs(),
            (low - close.shift(1)).abs(),
        ], axis=1).max(axis=1)
        atr = tr.rolling(window=14).mean()

        signals: list[TradeSignal] = []
        warmup = max(donchian_period, ma_slow) + 1

        in_position = False
        position_type = None  # "long" or "short"
        entry_price = 0.0
        stop_loss = 0.0
        take_profit = 0.0

        for i, dt in enumerate(trading_days):
            if i < warmup:
                continue

            prev_dt = trading_days[i - 1]
            c = close.loc[dt]
            o = open_price.loc[dt]
            cur_fast_ma = fast_ma.loc[dt]
            cur_slow_ma = slow_ma.loc[dt]
            prev_slow_ma = slow_ma.loc[prev_dt]
            cur_atr = atr.loc[dt]

            if pd.isna(cur_fast_ma) or pd.isna(cur_slow_ma) or pd.isna(prev_slow_ma) or pd.isna(cur_atr):
                continue

            is_uptrend = cur_slow_ma > prev_slow_ma
            is_downtrend = cur_slow_ma < prev_slow_ma

            if not in_position:
                # 상승 추세: 시가가 5MA 아래 → 매수 (눌림 진입)
                if is_uptrend and o < cur_fast_ma:
                    risk = cur_atr
                    if risk <= 0:
                        continue
                    in_position = True
                    position_type = "long"
                    entry_price = o
                    stop_loss = entry_price - risk
                    take_profit = entry_price + risk * rr_ratio
                    signals.append(TradeSignal(
                        date=dt.date(), amount=investment_amount, action=TradeAction.BUY
                    ))

                # 하락 추세: 시가가 5MA 위 → 매도 진입 (인버스/숏)
                # 주식 백테스트에서는 인버스 ETF 매수로 구현
                elif is_downtrend and o > cur_fast_ma:
                    risk = cur_atr
                    if risk <= 0:
                        continue
                    in_position = True
                    position_type = "short"
                    entry_price = o
                    stop_loss = entry_price + risk  # 숏: 위로 손절
                    take_profit = entry_price - risk * rr_ratio  # 숏: 아래로 익절
                    signals.append(TradeSignal(
                        date=dt.date(), amount=investment_amount, action=TradeAction.BUY
                    ))

            else:
                # 포지션 보유 중
                if position_type == "long":
                    # 손절
                    if c <= stop_loss:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0, action=TradeAction.SELL
                        ))
                        in_position = False
                    # 익절
                    elif c >= take_profit:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0, action=TradeAction.SELL
                        ))
                        in_position = False
                    # 추세 반전 시 청산
                    elif is_downtrend:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0, action=TradeAction.SELL
                        ))
                        in_position = False

                elif position_type == "short":
                    # 숏 손절 (가격 상승)
                    if c >= stop_loss:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0, action=TradeAction.SELL
                        ))
                        in_position = False
                    # 숏 익절 (가격 하락)
                    elif c <= take_profit:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0, action=TradeAction.SELL
                        ))
                        in_position = False
                    # 추세 반전 시 청산
                    elif is_uptrend:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0, action=TradeAction.SELL
                        ))
                        in_position = False

        return signals

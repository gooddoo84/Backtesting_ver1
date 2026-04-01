from __future__ import annotations

# 돌파 추세추종 전략
# 진입: Donchian 20 상단 돌파 + 거래량 >= 1.5x 평균 + 종가 > VWAP
# 손절: 진입가 - 1 ATR 또는 돌파 봉 저가 이탈
# 익절: +2R → 50% 청산, +3R → 잔량 트레일링 (직전 2봉 저가)

import pandas as pd

from strategies.base import Strategy, TradeAction, TradeSignal


class BreakoutTrendStrategy(Strategy):
    """돌파 추세추종 (Donchian + VWAP + ATR)"""

    name = "돌파 추세추종 (Breakout Trend)"
    strategy_id = "breakout_trend"
    description = (
        "20일 Donchian 채널 상단 돌파 + 거래량 1.5배 + VWAP 위 마감 시 진입. "
        "손절: 진입가 - 1ATR. 익절: +2R에서 50% 청산, +3R부터 트레일링."
    )

    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        donchian_period: int = params.get("breakout_donchian", 20)
        atr_period: int = params.get("breakout_atr", 14)
        vol_mult: float = params.get("breakout_vol_mult", 1.5)

        close = prices["Close"]
        high = prices["High"]
        low = prices["Low"]
        volume = prices["Volume"]

        # Donchian 상단 = 최근 N일 최고가
        donchian_upper = high.rolling(window=donchian_period).max()

        # ATR 계산
        tr = pd.concat([
            high - low,
            (high - close.shift(1)).abs(),
            (low - close.shift(1)).abs(),
        ], axis=1).max(axis=1)
        atr = tr.rolling(window=atr_period).mean()

        # 거래량 이동평균
        vol_avg = volume.rolling(window=donchian_period).mean()

        # VWAP (일중 데이터가 없으므로 일별 근사: 누적(종가*거래량) / 누적(거래량))
        # 일봉 기준에서는 rolling VWAP 사용
        typical_price = (high + low + close) / 3
        vwap = (typical_price * volume).rolling(window=donchian_period).sum() / \
               volume.rolling(window=donchian_period).sum()

        signals: list[TradeSignal] = []

        # 포지션 상태 추적
        in_position = False
        entry_price = 0.0
        stop_loss = 0.0
        breakout_low = 0.0
        r_unit = 0.0  # 1R = 리스크 단위
        partial_closed = False

        for i, dt in enumerate(trading_days):
            if i < donchian_period + 1:
                continue

            c = close.loc[dt]
            h = high.loc[dt]
            l = low.loc[dt]
            v = volume.loc[dt]
            prev_dt = trading_days[i - 1]

            if not in_position:
                # 진입 조건 체크
                prev_donchian = donchian_upper.loc[prev_dt]
                cur_vol_avg = vol_avg.loc[prev_dt]
                cur_vwap = vwap.loc[dt]
                cur_atr = atr.loc[dt]

                if pd.isna(prev_donchian) or pd.isna(cur_vol_avg) or pd.isna(cur_vwap) or pd.isna(cur_atr):
                    continue

                # 3가지 조건 모두 충족
                cond_breakout = c > prev_donchian       # 종가 돌파
                cond_volume = v >= cur_vol_avg * vol_mult  # 거래량 1.5배
                cond_vwap = c > cur_vwap                 # VWAP 위 마감

                if cond_breakout and cond_volume and cond_vwap:
                    in_position = True
                    entry_price = c
                    breakout_low = l
                    r_unit = cur_atr  # 1R = ATR
                    stop_loss = entry_price - r_unit
                    partial_closed = False
                    signals.append(TradeSignal(
                        date=dt.date(), amount=investment_amount, action=TradeAction.BUY
                    ))
            else:
                # 포지션 보유 중 — 손절/익절 체크
                prev2_low = low.iloc[max(0, i - 2):i].min()  # 직전 2봉 저가

                # 손절 조건: 종가 < 손절가 or 종가 < 돌파 봉 저가
                if c <= stop_loss or c <= breakout_low:
                    ratio = 1.0  # 전량 청산
                    signals.append(TradeSignal(
                        date=dt.date(), amount=ratio, action=TradeAction.SELL
                    ))
                    in_position = False
                    continue

                profit_r = (c - entry_price) / r_unit if r_unit > 0 else 0

                # 1차 익절: +2R → 50% 청산
                if not partial_closed and profit_r >= 2.0:
                    signals.append(TradeSignal(
                        date=dt.date(), amount=0.5, action=TradeAction.SELL
                    ))
                    partial_closed = True
                    # 손절을 진입가로 올림 (본전 스탑)
                    stop_loss = entry_price
                    continue

                # 2차 익절: +3R 이후 트레일링 (직전 2봉 저가 이탈 시)
                if partial_closed and profit_r >= 3.0:
                    if c <= prev2_low:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0, action=TradeAction.SELL
                        ))
                        in_position = False

        return signals

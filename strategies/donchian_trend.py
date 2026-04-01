from __future__ import annotations

# Trend-Following Donchian Channel 전략 (v2)
# Donchian 18 (변경 가능), 5이평, 20이평 기반 추세 추종
#
# 롱 진입 조건 (모두 충족):
#   1) 20MA 상승 (현재 > 전일)
#   2) 종가가 Donchian Upper 돌파 또는 시가 < 5MA (눌림)
#   → 더 강한 신호에서만 진입
#
# 숏 진입 조건 (모두 충족):
#   1) 20MA 하락 (현재 < 전일)
#   2) 종가가 Donchian Lower 이탈 또는 시가 > 5MA (반등)
#
# 손익비 2:1, 주기/이평 변경 가능

import pandas as pd

from strategies.base import Strategy, TradeAction, TradeSignal


class DonchianTrendStrategy(Strategy):
    """돈치안 채널 추세추종 (Donchian Trend Following)"""

    name = "돈치안 채널 추세추종 (Donchian Trend)"
    strategy_id = "donchian_trend"
    description = (
        "Donchian 채널 + 이동평균 추세추종. "
        "20MA 상승 + 채널 돌파 시 매수, 20MA 하락 + 채널 이탈 시 숏(인버스). "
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
        donchian_upper = high.rolling(window=donchian_period).max().shift(1)  # 전일 기준
        donchian_lower = low.rolling(window=donchian_period).min().shift(1)

        # ATR for stop/target
        tr = pd.concat([
            high - low,
            (high - close.shift(1)).abs(),
            (low - close.shift(1)).abs(),
        ], axis=1).max(axis=1)
        atr = tr.rolling(window=14).mean()

        signals: list[TradeSignal] = []
        warmup = max(donchian_period, ma_slow) + 2

        in_position = False
        position_type = None
        entry_price = 0.0
        stop_loss = 0.0
        take_profit = 0.0
        cooldown = 0  # 청산 후 재진입 대기

        for i, dt in enumerate(trading_days):
            if i < warmup:
                continue

            prev_dt = trading_days[i - 1]
            c = close.loc[dt]
            o = open_price.loc[dt]
            h = high.loc[dt]
            l = low.loc[dt]
            cur_fast_ma = fast_ma.loc[dt]
            cur_slow_ma = slow_ma.loc[dt]
            prev_slow_ma = slow_ma.loc[prev_dt]
            cur_atr = atr.loc[dt]
            dc_upper = donchian_upper.loc[dt]
            dc_lower = donchian_lower.loc[dt]

            if pd.isna(cur_fast_ma) or pd.isna(cur_slow_ma) or pd.isna(prev_slow_ma):
                continue
            if pd.isna(cur_atr) or cur_atr <= 0 or pd.isna(dc_upper) or pd.isna(dc_lower):
                continue

            is_uptrend = cur_slow_ma > prev_slow_ma
            is_downtrend = cur_slow_ma < prev_slow_ma

            if cooldown > 0:
                cooldown -= 1

            if not in_position and cooldown == 0:
                # ── 롱 진입: 20MA 상승 + (채널 상단 돌파 OR 5MA 아래 눌림) ──
                channel_breakout_long = c > dc_upper
                pullback_long = o < cur_fast_ma and c > cur_fast_ma  # 5MA 아래 시가 → 위 종가

                if is_uptrend and (channel_breakout_long or pullback_long):
                    risk = cur_atr * 1.5  # 넉넉한 손절폭
                    in_position = True
                    position_type = "long"
                    entry_price = c
                    stop_loss = entry_price - risk
                    take_profit = entry_price + risk * rr_ratio
                    signals.append(TradeSignal(
                        date=dt.date(), amount=investment_amount,
                        action=TradeAction.BUY,
                    ))

                # ── 숏 진입: 20MA 하락 + (채널 하단 이탈 OR 5MA 위 반등) ──
                elif is_downtrend:
                    channel_breakout_short = c < dc_lower
                    pullback_short = o > cur_fast_ma and c < cur_fast_ma

                    if channel_breakout_short or pullback_short:
                        risk = cur_atr * 1.5
                        in_position = True
                        position_type = "short"
                        entry_price = c
                        stop_loss = entry_price + risk
                        take_profit = entry_price - risk * rr_ratio
                        signals.append(TradeSignal(
                            date=dt.date(), amount=investment_amount,
                            action=TradeAction.SHORT_ENTRY,
                        ))

            elif in_position:
                if position_type == "long":
                    if l <= stop_loss or h >= take_profit or is_downtrend:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0,
                            action=TradeAction.SELL,
                        ))
                        in_position = False
                        position_type = None
                        cooldown = 3  # 3일 재진입 대기

                elif position_type == "short":
                    if h >= stop_loss or l <= take_profit or is_uptrend:
                        signals.append(TradeSignal(
                            date=dt.date(), amount=1.0,
                            action=TradeAction.SHORT_EXIT,
                        ))
                        in_position = False
                        position_type = None
                        cooldown = 3

        return signals

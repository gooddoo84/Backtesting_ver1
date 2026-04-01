# Design Ref: §4.10 — 거래일 보정 유틸리티
# Plan SC: 거래일 보정이 정확하게 동작 (휴장일 건너뛰기)

from __future__ import annotations

from datetime import date
from typing import Optional

import pandas as pd


def adjust_to_trading_day(
    target_date: date,
    trading_days: pd.DatetimeIndex,
) -> Optional[date]:
    """
    목표일이 비거래일이면 가장 가까운 다음 거래일로 보정한다.

    Args:
        target_date: 목표 매수일
        trading_days: 실제 거래일 인덱스

    Returns:
        보정된 거래일. 기간 외이면 None.
    """
    target_ts = pd.Timestamp(target_date)

    # 정확히 거래일이면 그대로 반환
    if target_ts in trading_days:
        return target_date

    # 다음 거래일 찾기
    future_days = trading_days[trading_days >= target_ts]
    if len(future_days) == 0:
        return None

    return future_days[0].date()


def get_weekly_trading_days(
    trading_days: pd.DatetimeIndex,
    weekday: int = 0,
) -> pd.DatetimeIndex:
    """
    특정 요일(기본 월요일)에 해당하거나 보정된 거래일 목록 반환.

    매주 해당 요일이 거래일이면 그대로, 비거래일이면 그 주의 다음 거래일.
    """
    # 전체 기간에서 해당 요일인 날짜 생성
    all_dates = pd.date_range(trading_days.min(), trading_days.max(), freq="D")
    target_dates = all_dates[all_dates.weekday == weekday]

    result = []
    for d in target_dates:
        adjusted = adjust_to_trading_day(d.date(), trading_days)
        if adjusted is not None:
            result.append(pd.Timestamp(adjusted))

    # 중복 제거 (같은 주에 보정된 날이 겹칠 수 있음)
    return pd.DatetimeIndex(sorted(set(result)))


def get_month_end_trading_days(
    trading_days: pd.DatetimeIndex,
) -> pd.DatetimeIndex:
    """매월 마지막 거래일 목록 반환."""
    df = pd.Series(trading_days, index=trading_days)
    return pd.DatetimeIndex(df.groupby(df.dt.to_period("M")).last().values)


def get_year_start_trading_days(
    trading_days: pd.DatetimeIndex,
) -> pd.DatetimeIndex:
    """매년 첫 거래일 목록 반환."""
    df = pd.Series(trading_days, index=trading_days)
    return pd.DatetimeIndex(df.groupby(df.dt.to_period("Y")).first().values)

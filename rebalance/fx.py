from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st
import yfinance as yf


FX_TICKER = "USDKRW=X"


@st.cache_data(ttl=3600)
def load_fx_data(start: date, end: date) -> pd.Series:
    """USD/KRW 일봉 종가를 로드하고 forward-fill 처리하여 반환한다."""
    df = yf.download(FX_TICKER, start=str(start), end=str(end), progress=False)

    if df is None or df.empty:
        raise ValueError(f"환율 데이터를 가져올 수 없습니다: {FX_TICKER} ({start}~{end})")

    if isinstance(df.columns, pd.MultiIndex):
        df = df.droplevel(level=1, axis=1)

    fx = df["Close"].squeeze()
    # 비거래일(주말·공휴일) 누락 → forward-fill
    full_range = pd.date_range(start, end, freq="D")
    fx = fx.reindex(full_range).ffill().bfill()
    fx.name = "USDKRW"
    return fx


def get_fx_rate(fx_series: pd.Series, target_date: date) -> float:
    """특정 날짜의 환율을 반환한다. 없으면 가장 가까운 이전 값."""
    ts = pd.Timestamp(target_date)
    if ts in fx_series.index:
        return float(fx_series.loc[ts])
    # 이전 거래일 환율
    prev = fx_series.loc[:ts]
    if len(prev) == 0:
        return float(fx_series.iloc[0])
    return float(prev.iloc[-1])


def convert_krw_to_usd(
    krw_amount: float,
    fx_rate: float,
    spread: float = 0.002,
) -> tuple[float, float]:
    """
    원화를 달러로 환전한다.

    Returns:
        (usd_amount, fx_cost_krw): 환전된 달러 금액, 환전 비용(원화)
    """
    fx_cost_krw = krw_amount * spread
    net_krw = krw_amount - fx_cost_krw
    usd_amount = net_krw / fx_rate
    return usd_amount, fx_cost_krw

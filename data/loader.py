# Design Ref: §4.2 — yfinance를 래핑하여 ETF 가격 데이터 로딩

from datetime import date

import pandas as pd
import streamlit as st
import yfinance as yf


@st.cache_data(ttl=3600)
def load_price_data(ticker: str, start: date, end: date) -> pd.DataFrame:
    """
    yfinance에서 가격 데이터를 로딩한다.

    Args:
        ticker: ETF 티커 (예: "069500.KS")
        start: 시작일
        end: 종료일

    Returns:
        DataFrame with columns: [Open, High, Low, Close, Volume], DatetimeIndex

    Raises:
        ValueError: 데이터가 비어있을 경우
    """
    df = yf.download(ticker, start=str(start), end=str(end), progress=False)

    if df.empty:
        raise ValueError(f"데이터가 없습니다: {ticker} ({start} ~ {end})")

    # yfinance가 MultiIndex 컬럼을 반환할 수 있음 (단일 티커에서도)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df


def get_trading_days(prices: pd.DataFrame) -> pd.DatetimeIndex:
    """가격 데이터에서 실제 거래일 인덱스를 추출한다."""
    return prices.index

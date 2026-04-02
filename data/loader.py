from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st
import yfinance as yf


@st.cache_data(ttl=3600)
def load_price_data(ticker: str, start: date, end: date) -> pd.DataFrame:
    """yfinance에서 가격 데이터를 로딩한다."""
    try:
        df = yf.download(ticker, start=str(start), end=str(end), progress=False)
    except Exception as e:
        raise ValueError(f"다운로드 실패: {ticker} — {e}")

    if df is None or df.empty:
        raise ValueError(f"데이터가 없습니다: {ticker} ({start} ~ {end})")

    # yfinance MultiIndex 컬럼 처리 (최신 버전 대응)
    if isinstance(df.columns, pd.MultiIndex):
        df = df.droplevel(level=1, axis=1)

    # 컬럼명 정리
    df.columns = [str(c).strip() for c in df.columns]

    # 필수 컬럼 확인
    required = {"Close"}
    if not required.issubset(set(df.columns)):
        raise ValueError(f"필수 컬럼 누락: {required - set(df.columns)}")

    return df


def get_trading_days(prices: pd.DataFrame) -> pd.DatetimeIndex:
    """가격 데이터에서 실제 거래일 인덱스를 추출한다."""
    return prices.index

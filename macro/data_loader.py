from __future__ import annotations

# Design Ref: S3.2 -- FRED API + yfinance 데이터 수집

import os
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st
import yfinance as yf

from macro.config import ASSETS, MACRO_INDICATORS, PERCENTILE_LOOKBACK_YEARS


def get_fred_api_key() -> str | None:
    """st.secrets -> 환경변수 -> None 순으로 API 키 탐색."""
    try:
        return st.secrets["FRED_API_KEY"]
    except (KeyError, FileNotFoundError):
        return os.environ.get("FRED_API_KEY")


@st.cache_data(ttl=21600, show_spinner=False)
def load_fred_series(series_id: str, start: str) -> pd.Series | None:
    """FRED API에서 단일 시리즈 로드. 실패 시 None."""
    api_key = get_fred_api_key()
    if not api_key:
        return None
    try:
        from fredapi import Fred
        fred = Fred(api_key=api_key)
        data = fred.get_series(series_id, observation_start=start)
        if data is not None and not data.empty:
            return data.dropna()
    except Exception:
        pass
    return None


@st.cache_data(ttl=3600, show_spinner=False)
def load_vix_data(period: str = "10y") -> pd.Series | None:
    """yfinance에서 VIX 로드."""
    try:
        df = yf.download("^VIX", period=period, progress=False)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df = df.droplevel(level=1, axis=1)
        close = df["Close"]
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]
        return close.dropna()
    except Exception:
        return None


def load_all_macro_data() -> dict[str, pd.Series | None]:
    """config의 모든 지표를 로드하여 {indicator_id: Series} 반환."""
    lookback_start = (datetime.now() - timedelta(days=PERCENTILE_LOOKBACK_YEARS * 365 + 365)).strftime("%Y-%m-%d")
    result: dict[str, pd.Series | None] = {}

    for _axis, indicators in MACRO_INDICATORS.items():
        for ind_id, meta in indicators.items():
            if meta.get("source") == "yfinance":
                result[ind_id] = load_vix_data()
            else:
                result[ind_id] = load_fred_series(meta["fred_id"], lookback_start)

    return result


def is_demo_mode() -> bool:
    """FRED API 키가 없으면 데모 모드."""
    return get_fred_api_key() is None


def get_demo_data() -> dict[str, float]:
    """데모용 하드코딩 최신값."""
    return {
        "M2SL": 4.2,      # M2 YoY %
        "WALCL": -3.1,     # Fed BS YoY %
        "NAPM": 52.1,      # ISM PMI
        "PAYEMS": 180.0,   # 비농업 고용 변화 (천명)
        "DFII10": 1.85,    # 실질금리 %
        "T10Y2Y": 0.25,    # 10Y-2Y 스프레드 %
        "BAMLC0A4CBBB": 1.42,  # BBB Credit Spread %
        "VIX": 18.5,       # VIX
    }


def get_demo_percentiles() -> dict[str, float]:
    """데모용 백분위."""
    return {
        "M2SL": 55.0,
        "WALCL": 30.0,
        "NAPM": 58.0,
        "PAYEMS": 62.0,
        "DFII10": 72.0,
        "T10Y2Y": 45.0,
        "BAMLC0A4CBBB": 40.0,
        "VIX": 48.0,
    }

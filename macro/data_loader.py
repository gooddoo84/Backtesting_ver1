from __future__ import annotations

# FRED API(거시지표) + yfinance(VIX, 자산가격) 하이브리드 데이터 수집

import os
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st
import yfinance as yf

from macro.config import ASSETS, PERCENTILE_LOOKBACK_YEARS

# FRED 지표 매핑: indicator_id -> FRED series ID
FRED_SERIES = {
    "M2SL": "M2SL",           # 미국 M2 통화량
    "WALCL": "WALCL",         # Fed 대차대조표
    "NAPM": "INDPRO",         # 산업생산지수 (ISM PMI 대용)
    "PAYEMS": "PAYEMS",       # 비농업 고용
    "DGS10": "DGS10",         # 10년 국채 금리
    "DFII10": "DFII10",       # 실질금리 (TIPS 10Y)
    "T10Y2Y": "T10Y2Y",       # 10Y-2Y 스프레드
    "BAMLC0A4CBBB": "BAMLC0A4CBBB",  # BBB Credit Spread
}


def _get_fred_api_key() -> str | None:
    """Streamlit secrets -> 환경변수 -> None."""
    try:
        return st.secrets["FRED_API_KEY"]
    except (KeyError, FileNotFoundError, AttributeError):
        return os.environ.get("FRED_API_KEY")


def _safe_yf_download(ticker: str, period: str = "10y") -> pd.Series | None:
    """yfinance 종가 안전 로드."""
    try:
        df = yf.download(ticker, period=period, progress=False)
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


@st.cache_data(ttl=21600, show_spinner=False)
def _load_fred_data(api_key: str) -> dict[str, pd.Series | None]:
    """FRED API에서 모든 거시지표 로드. 6시간 캐시."""
    result: dict[str, pd.Series | None] = {}
    start = (datetime.now() - timedelta(days=PERCENTILE_LOOKBACK_YEARS * 365 + 365)).strftime("%Y-%m-%d")

    try:
        from fredapi import Fred
        fred = Fred(api_key=api_key)
    except Exception:
        return {k: None for k in FRED_SERIES}

    for ind_id, series_id in FRED_SERIES.items():
        try:
            data = fred.get_series(series_id, observation_start=start)
            if data is not None and not data.empty:
                result[ind_id] = data.dropna()
            else:
                result[ind_id] = None
        except Exception:
            result[ind_id] = None

    return result


@st.cache_data(ttl=3600, show_spinner=False)
def load_all_macro_data() -> dict[str, pd.Series | None]:
    """FRED(거시지표) + yfinance(VIX) 통합 로드."""
    api_key = _get_fred_api_key()

    if api_key:
        data = _load_fred_data(api_key)
    else:
        # FRED 키 없으면 yfinance 프록시로 대체
        data = _load_yfinance_fallback()

    # VIX는 항상 yfinance
    data["VIX"] = _safe_yf_download("^VIX")

    return data


def _load_yfinance_fallback() -> dict[str, pd.Series | None]:
    """FRED 없을 때 yfinance 프록시."""
    data: dict[str, pd.Series | None] = {}

    tnx = _safe_yf_download("^TNX")
    data["DGS10"] = tnx
    data["DFII10"] = tnx  # 실질금리 대용

    irx = _safe_yf_download("^IRX")
    if tnx is not None and irx is not None:
        common = tnx.index.intersection(irx.index)
        data["T10Y2Y"] = (tnx.loc[common] - irx.loc[common]).dropna() if len(common) > 0 else None
    else:
        data["T10Y2Y"] = None

    # 나머지는 None (데모 백분위 50 사용)
    for k in ("M2SL", "WALCL", "NAPM", "PAYEMS", "BAMLC0A4CBBB"):
        data[k] = None

    return data


def is_fred_connected() -> bool:
    """FRED API 키가 설정되어 있는지."""
    return _get_fred_api_key() is not None

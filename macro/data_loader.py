from __future__ import annotations

# yfinance만 사용하여 거시지표 + 자산가격 수집 (FRED API 불필요)

import pandas as pd
import streamlit as st
import yfinance as yf

from macro.config import ASSETS


def _safe_download(ticker: str, period: str = "10y") -> pd.Series | None:
    """yfinance에서 종가를 안전하게 로드."""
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


@st.cache_data(ttl=3600, show_spinner=False)
def load_macro_from_yfinance() -> dict[str, pd.Series | None]:
    """yfinance에서 거시지표 프록시 데이터를 로드."""
    data: dict[str, pd.Series | None] = {}

    # VIX
    data["VIX"] = _safe_download("^VIX")

    # 미국 10년 국채 금리 (% 단위)
    tnx = _safe_download("^TNX")
    data["DGS10"] = tnx

    # 미국 13주 T-Bill (단기금리 프록시)
    irx = _safe_download("^IRX")

    # 수익률곡선 프록시: 10Y - 3M
    if tnx is not None and irx is not None:
        common = tnx.index.intersection(irx.index)
        if len(common) > 0:
            data["T10Y2Y"] = (tnx.loc[common] - irx.loc[common]).dropna()
        else:
            data["T10Y2Y"] = None
    else:
        data["T10Y2Y"] = None

    # Credit Spread 프록시: HYG(하이일드) vs TLT(국채) 스프레드
    hyg = _safe_download("HYG")
    tlt = _safe_download("TLT")
    if hyg is not None and tlt is not None:
        common = hyg.index.intersection(tlt.index)
        if len(common) > 0:
            # HYG/TLT 비율이 낮을수록 크레딧 스프레드 확대
            ratio = (hyg.loc[common] / tlt.loc[common]).dropna()
            # 역수: 높을수록 스프레드 넓음
            data["CREDIT_SPREAD"] = (1.0 / ratio * 100).dropna() if not ratio.empty else None
        else:
            data["CREDIT_SPREAD"] = None
    else:
        data["CREDIT_SPREAD"] = None

    # 유동성 프록시: SPY 거래량 (유동성의 간접 지표)
    spy_vol = None
    try:
        spy_df = yf.download("SPY", period="10y", progress=False)
        if spy_df is not None and not spy_df.empty:
            if isinstance(spy_df.columns, pd.MultiIndex):
                spy_df = spy_df.droplevel(level=1, axis=1)
            spy_vol = spy_df["Volume"].dropna()
    except Exception:
        pass
    data["LIQUIDITY_PROXY"] = spy_vol

    # 실물경제 프록시: XLI(산업재 ETF) 상대강도
    xli = _safe_download("XLI")
    spy_close = _safe_download("SPY")
    if xli is not None and spy_close is not None:
        common = xli.index.intersection(spy_close.index)
        if len(common) > 0:
            data["PMI_PROXY"] = (xli.loc[common] / spy_close.loc[common] * 100).dropna()
        else:
            data["PMI_PROXY"] = None
    else:
        data["PMI_PROXY"] = None

    return data


@st.cache_data(ttl=3600, show_spinner=False)
def load_asset_prices() -> dict[str, pd.Series | None]:
    """K-올웨더 6자산 가격 로드."""
    result: dict[str, pd.Series | None] = {}
    for asset_id, meta in ASSETS.items():
        result[asset_id] = _safe_download(meta["ticker"])
    return result

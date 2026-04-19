from __future__ import annotations

# 유사 패턴 검색: 일간 지표(yfinance) 기반 변화 벡터 비교

import numpy as np
import pandas as pd

from macro.config import ASSETS


# 검색에 사용할 일간 지표 (yfinance에서 직접 구할 수 있는 것들)
SIMILARITY_TICKERS = {
    "VIX": "^VIX",
    "TNX": "^TNX",       # 10Y 금리
    "TLT": "TLT",        # 채권 (금리 역방향 프록시)
    "HYG": "HYG",        # 하이일드 (크레딧 프록시)
    "XLI": "XLI",        # 산업재 (실물 프록시)
    "SPY": "SPY",        # 미국 주식 (유동성/심리 프록시)
    "GLD": "GLD",        # 금 (실질금리 역방향)
}


def _load_similarity_data() -> dict[str, pd.Series]:
    """유사도 계산용 일간 데이터 로드."""
    import yfinance as yf
    import streamlit as st

    @st.cache_data(ttl=3600, show_spinner=False)
    def _fetch():
        result = {}
        for key, ticker in SIMILARITY_TICKERS.items():
            try:
                df = yf.download(ticker, period="10y", progress=False)
                if df is not None and not df.empty:
                    if isinstance(df.columns, pd.MultiIndex):
                        df = df.droplevel(level=1, axis=1)
                    result[key] = df["Close"].dropna()
                else:
                    result[key] = pd.Series(dtype=float)
            except Exception:
                result[key] = pd.Series(dtype=float)
        return result

    return _fetch()


def _build_change_vector(
    data: dict[str, pd.Series],
    common_index: pd.DatetimeIndex,
    end_pos: int,
    window: int,
) -> np.ndarray | None:
    """end_pos에서 window 기간 동안의 변화율 벡터."""
    if end_pos < window or end_pos >= len(common_index):
        return None

    values = []
    end_date = common_index[end_pos]
    start_date = common_index[end_pos - window]

    for key in SIMILARITY_TICKERS:
        series = data.get(key)
        if series is None or series.empty:
            values.append(0.0)
            continue
        try:
            s_mask = series.index <= start_date
            e_mask = series.index <= end_date
            if not s_mask.any() or not e_mask.any():
                values.append(0.0)
                continue
            s_val = float(series[s_mask].iloc[-1])
            e_val = float(series[e_mask].iloc[-1])
            if s_val != 0:
                values.append((e_val - s_val) / abs(s_val) * 100)
            else:
                values.append(0.0)
        except Exception:
            values.append(0.0)

    arr = np.array(values)
    if np.all(arr == 0):
        return None
    return arr


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def find_similar_periods(
    window: int,
    top_n: int = 5,
    step: int = 5,
    max_years: int = 10,
) -> list[dict]:
    """현재 거시지표 변화 패턴과 유사한 과거 구간 Top-N."""
    data = _load_similarity_data()

    spy = data.get("SPY")
    if spy is None or len(spy) < window * 3:
        return []
    common_index = spy.index

    # max_years 제한
    cutoff = common_index[-1] - pd.DateOffset(years=max_years)
    valid_mask = common_index >= cutoff
    common_index = common_index[valid_mask]

    total = len(common_index)

    # 현재 벡터
    current_vec = _build_change_vector(data, common_index, total - 1, window)
    if current_vec is None:
        return []

    # 과거 탐색 (최근 6개월 제외)
    skip = min(126, total // 4)
    results = []

    for end_pos in range(total - skip, window + 5, -step):
        past_vec = _build_change_vector(data, common_index, end_pos, window)
        if past_vec is None:
            continue
        sim = _cosine_similarity(current_vec, past_vec)

        results.append({
            "similarity": round(sim * 100, 1),
            "start_date": common_index[end_pos - window].date(),
            "end_date": common_index[end_pos].date(),
            "current_vec": current_vec.tolist(),
            "past_vec": past_vec.tolist(),
        })

    results.sort(key=lambda x: x["similarity"], reverse=True)
    return results[:top_n]


def get_asset_returns_for_period(
    start_date,
    end_date,
) -> dict[str, dict]:
    """특정 기간 동안 각 K-올웨더 자산의 수익률."""
    import streamlit as st

    @st.cache_data(ttl=3600, show_spinner=False)
    def _fetch(start_str: str, end_str: str) -> dict[str, dict]:
        import yfinance as yf

        result: dict[str, dict] = {}
        for asset_id, meta in ASSETS.items():
            try:
                df = yf.download(meta["ticker"], start=start_str, end=end_str, progress=False)
                if df is None or df.empty:
                    result[asset_id] = {"return_pct": None}
                    continue
                if isinstance(df.columns, pd.MultiIndex):
                    df = df.droplevel(level=1, axis=1)
                close = df["Close"]
                if isinstance(close, pd.DataFrame):
                    close = close.iloc[:, 0]
                if len(close) < 2:
                    result[asset_id] = {"return_pct": None}
                    continue
                start_p = float(close.iloc[0])
                end_p = float(close.iloc[-1])
                ret = (end_p - start_p) / start_p * 100 if start_p != 0 else 0.0
                result[asset_id] = {
                    "return_pct": round(ret, 2),
                    "start_price": round(start_p, 2),
                    "end_price": round(end_p, 2),
                    "start_date": str(close.index[0].date()),
                    "end_date": str(close.index[-1].date()),
                }
            except Exception:
                result[asset_id] = {"return_pct": None}
        return result

    end_padded = str((pd.Timestamp(end_date) + pd.Timedelta(days=5)).date())
    return _fetch(str(start_date), end_padded)


def get_forward_returns(
    end_date,
    forward_days: int,
) -> dict[str, dict]:
    """유사 구간 이후 forward_days 동안의 자산 수익률."""
    import streamlit as st

    @st.cache_data(ttl=3600, show_spinner=False)
    def _fetch(start_str: str, end_str: str, fwd_days: int) -> dict[str, dict]:
        import yfinance as yf

        result: dict[str, dict] = {}
        for asset_id, meta in ASSETS.items():
            try:
                df = yf.download(meta["ticker"], start=start_str, end=end_str, progress=False)
                if df is None or df.empty:
                    result[asset_id] = {"return_pct": None}
                    continue
                if isinstance(df.columns, pd.MultiIndex):
                    df = df.droplevel(level=1, axis=1)
                close = df["Close"]
                if isinstance(close, pd.DataFrame):
                    close = close.iloc[:, 0]
                if len(close) < 2:
                    result[asset_id] = {"return_pct": None}
                    continue
                start_p = float(close.iloc[0])
                end_idx = min(fwd_days, len(close) - 1)
                end_p = float(close.iloc[end_idx])
                ret = (end_p - start_p) / start_p * 100 if start_p != 0 else 0.0
                result[asset_id] = {"return_pct": round(ret, 2)}
            except Exception:
                result[asset_id] = {"return_pct": None}
        return result

    fwd_end = str((pd.Timestamp(end_date) + pd.Timedelta(days=int(forward_days * 1.5))).date())
    return _fetch(str(end_date), fwd_end, forward_days)


# 지표 한글명
_TICKER_NAMES = {
    "VIX": "VIX(공포지수)",
    "TNX": "10Y 금리",
    "TLT": "장기채권",
    "HYG": "하이일드채권",
    "XLI": "산업재",
    "SPY": "미국주식",
    "GLD": "금",
}


def explain_similarity(match: dict) -> str:
    """유사 구간이 왜 유사한지 자연어 설명."""
    current = match.get("current_vec", [])
    past = match.get("past_vec", [])
    keys = list(SIMILARITY_TICKERS.keys())

    if not current or not past or len(current) != len(keys):
        return ""

    same_dir = []
    for i, key in enumerate(keys):
        c = current[i]
        p = past[i]
        name = _TICKER_NAMES.get(key, key)
        if (c > 1 and p > 1) or (c < -1 and p < -1):
            direction = "상승" if c > 0 else "하락"
            same_dir.append((name, direction, abs(c), abs(p)))

    if not same_dir:
        return "전반적인 지표 변화 방향이 유사합니다."

    same_dir.sort(key=lambda x: x[2] + x[3], reverse=True)
    top3 = same_dir[:3]

    parts = []
    for name, direction, c_mag, p_mag in top3:
        parts.append(f"{name} 모두 {direction}(현재 {c_mag:.1f}% vs 당시 {p_mag:.1f}%)")

    return f"{', '.join(parts)}. 주요 지표의 변화 방향과 크기가 유사합니다."

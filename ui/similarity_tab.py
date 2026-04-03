from __future__ import annotations

import pandas as pd
import streamlit as st

from macro.config import ASSETS, TREND_PERIODS
from macro.similarity_engine import (
    find_similar_periods,
    get_asset_returns_for_period,
    get_forward_returns,
)


def render_similarity_tab() -> None:
    """유사 패턴 검색 탭."""
    c1, c2 = st.columns([2, 2])
    with c1:
        lookback_label = st.selectbox(
            "현재 패턴 기간",
            list(TREND_PERIODS.keys()),
            index=1,
            key="sim_lookback",
        )
    with c2:
        search_years = st.selectbox(
            "검색 범위",
            list(range(1, 11)),
            index=9,
            format_func=lambda y: f"과거 {y}년",
            key="sim_range",
        )

    window = TREND_PERIODS[lookback_label]

    with st.spinner("유사 패턴 검색 중..."):
        similar = find_similar_periods(window=window, top_n=5, step=5, max_years=search_years)

    if not similar:
        st.warning("유사 패턴을 찾을 수 없습니다.")
        return

    st.markdown(
        f'<div style="font-size:0.85rem;color:#9ca3af;margin-bottom:0.8rem;">'
        f'최근 {lookback_label} 지표 변화 패턴과 가장 유사한 과거 구간 Top {len(similar)}'
        f'</div>',
        unsafe_allow_html=True,
    )

    for rank, match in enumerate(similar, 1):
        _render_match(rank, match, lookback_label)


def _render_match(rank: int, match: dict, period_label: str) -> None:
    """유사 구간 카드."""
    sim = match["similarity"]
    start_date = match["start_date"]
    end_date = match["end_date"]

    sim_color = "#34d399" if sim >= 70 else "#fbbf24" if sim >= 50 else "#9ca3af"

    # 해당 기간 자산 수익률
    period_ret = get_asset_returns_for_period(start_date, end_date)
    fwd_1w = get_forward_returns(end_date, 5)
    fwd_1m = get_forward_returns(end_date, 21)
    fwd_1q = get_forward_returns(end_date, 63)

    st.markdown(
        f'<div style="background:#111111;border:1px solid #4b5563;border-radius:10px;'
        f'padding:0.8rem 1rem;margin-bottom:0.5rem;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;">'
        f'<span style="font-size:0.9rem;font-weight:700;color:#d1d5db;">#{rank}</span>'
        f'<span style="font-size:0.82rem;color:#9ca3af;">{start_date} ~ {end_date}</span>'
        f'<span style="font-size:0.9rem;font-weight:700;color:{sim_color};">'
        f'유사도 {sim:.0f}%</span></div></div>',
        unsafe_allow_html=True,
    )

    rows = []
    for asset_id, meta in ASSETS.items():
        pr = period_ret.get(asset_id, {}).get("return_pct")
        w1 = fwd_1w.get(asset_id, {}).get("return_pct")
        m1 = fwd_1m.get(asset_id, {}).get("return_pct")
        q1 = fwd_1q.get(asset_id, {}).get("return_pct")

        rows.append({
            "자산": meta["name"],
            f"해당기간({period_label})": _f(pr),
            "이후 1주": _f(w1),
            "이후 1개월": _f(m1),
            "이후 1분기": _f(q1),
        })

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def _f(val) -> str:
    if val is None:
        return "N/A"
    return f"{val:+.1f}%"

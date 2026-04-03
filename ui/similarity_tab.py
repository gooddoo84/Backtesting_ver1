from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from macro.config import ASSETS, ASSET_COLORS, TREND_PERIODS
from macro.similarity_engine import (
    explain_similarity,
    find_similar_periods,
    get_asset_returns_for_period,
    get_forward_returns,
)


def render_similarity_tab() -> None:
    """유사패턴분석 탭."""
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


def _calc_suggested_allocation(fwd_returns: dict[str, dict]) -> dict[str, float]:
    """이후 수익률 기반 추천 비중. 수익률 높을수록 비중 높게, 최소 5%."""
    import math

    scores: dict[str, float] = {}
    for asset_id in ASSETS:
        ret = fwd_returns.get(asset_id, {}).get("return_pct")
        # 수익률이 없으면 중립(0), 있으면 그 값을 점수로
        scores[asset_id] = ret if ret is not None else 0.0

    # softmax 정규화
    max_s = max(scores.values()) if scores else 0
    exp_vals = {k: math.exp((v - max_s) / 5) for k, v in scores.items()}
    total = sum(exp_vals.values())
    if total == 0:
        n = len(ASSETS)
        return {k: round(100.0 / n, 1) for k in ASSETS}

    raw = {k: v / total * 100 for k, v in exp_vals.items()}

    # 최소 5%
    for k in raw:
        if raw[k] < 5.0:
            raw[k] = 5.0
    total2 = sum(raw.values())
    return {k: round(v / total2 * 100, 1) for k, v in raw.items()}


def _render_match(rank: int, match: dict, period_label: str) -> None:
    """유사 구간 카드 + 자산 수익률 테이블 + 추천 파이차트."""
    sim = match["similarity"]
    start_date = match["start_date"]
    end_date = match["end_date"]

    sim_color = "#34d399" if sim >= 70 else "#fbbf24" if sim >= 50 else "#9ca3af"

    period_ret = get_asset_returns_for_period(start_date, end_date)
    fwd_1w = get_forward_returns(end_date, 5)
    fwd_1m = get_forward_returns(end_date, 21)
    fwd_1q = get_forward_returns(end_date, 63)

    # 이후 1개월 기준 추천 비중
    allocation = _calc_suggested_allocation(fwd_1m)

    # 헤더
    st.markdown(
        f'<div style="background:#111111;border:1px solid #4b5563;border-radius:10px;'
        f'padding:0.8rem 1rem;margin-bottom:0.3rem;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;">'
        f'<span style="font-size:0.9rem;font-weight:700;color:#d1d5db;">#{rank}</span>'
        f'<span style="font-size:0.82rem;color:#9ca3af;">{start_date} ~ {end_date}</span>'
        f'<span style="font-size:0.9rem;font-weight:700;color:{sim_color};">'
        f'유사도 {sim:.0f}%</span></div></div>',
        unsafe_allow_html=True,
    )

    # 유사 근거 설명
    explanation = explain_similarity(match)
    if explanation:
        st.markdown(
            f'<div style="font-size:0.8rem;color:#9ca3af;padding:0.3rem 0.5rem;margin-bottom:0.3rem;">'
            f'{explanation}</div>',
            unsafe_allow_html=True,
        )

    # 왼쪽: 수익률 테이블 / 오른쪽: 파이차트
    col_table, col_pie = st.columns([3, 1.2])

    with col_table:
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

    with col_pie:
        st.markdown(
            '<div style="font-size:0.78rem;font-weight:600;color:#d1d5db;margin-bottom:0.3rem;">'
            '유사도 기반 추천 포트폴리오</div>',
            unsafe_allow_html=True,
        )

        names = [ASSETS[k]["name"] for k in allocation]
        values = list(allocation.values())
        colors = [ASSET_COLORS.get(k, "#9ca3af") for k in allocation]

        fig = go.Figure(go.Pie(
            labels=names,
            values=values,
            marker=dict(colors=colors),
            textinfo="percent",
            textfont=dict(color="#ffffff", size=12, family="Pretendard"),
            hole=0.4,
            insidetextorientation="horizontal",
        ))
        fig.update_layout(
            height=160,
            margin=dict(l=0, r=0, t=0, b=0),
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#d1d5db"),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        # 비중 리스트
        items_html = ""
        for asset_id, pct in allocation.items():
            name = ASSETS[asset_id]["name"]
            color = ASSET_COLORS.get(asset_id, "#9ca3af")
            items_html += (
                f'<div style="display:flex;align-items:center;gap:0.4rem;'
                f'font-size:0.78rem;padding:0.15rem 0;">'
                f'<span style="width:12px;height:12px;border-radius:2px;'
                f'background:{color};flex-shrink:0;"></span>'
                f'<span style="color:#d1d5db;flex:1;">{name}</span>'
                f'<span style="color:#d1d5db;font-weight:600;">{pct:.1f}%</span>'
                f'</div>'
            )
        st.markdown(items_html, unsafe_allow_html=True)


def _f(val) -> str:
    if val is None:
        return "N/A"
    return f"{val:+.1f}%"

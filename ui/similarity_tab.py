from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from macro.config import ASSETS, ASSET_COLORS, TREND_PERIODS
from macro.chatbot import answer_question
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

    # 각 매치의 forward 1m returns 수집 (종합 계산용)
    all_fwd_1m: list[tuple[float, dict[str, dict]]] = []

    for rank, match in enumerate(similar, 1):
        fwd_1m = _render_match(rank, match, lookback_label)
        all_fwd_1m.append((match["similarity"], fwd_1m))

    # 맨 아래: 종합 추천 포트폴리오
    combined_alloc = None
    weighted_returns = None
    if len(all_fwd_1m) >= 2:
        combined_alloc, weighted_returns = _render_combined_recommendation(all_fwd_1m)

    # 챗봇
    _render_chatbot(similar, combined_alloc, weighted_returns)


def _calc_suggested_allocation(fwd_returns: dict[str, dict]) -> dict[str, float]:
    """이후 수익률 기반 추천 비중."""
    scores: dict[str, float] = {}
    for asset_id in ASSETS:
        ret = fwd_returns.get(asset_id, {}).get("return_pct")
        scores[asset_id] = ret if ret is not None else 0.0

    max_s = max(scores.values()) if scores else 0
    exp_vals = {k: math.exp((v - max_s) / 5) for k, v in scores.items()}
    total = sum(exp_vals.values())
    if total == 0:
        n = len(ASSETS)
        return {k: round(100.0 / n, 1) for k in ASSETS}

    raw = {k: v / total * 100 for k, v in exp_vals.items()}
    for k in raw:
        if raw[k] < 5.0:
            raw[k] = 5.0
    total2 = sum(raw.values())
    return {k: round(v / total2 * 100, 1) for k, v in raw.items()}


def _render_match(rank: int, match: dict, period_label: str) -> dict[str, dict]:
    """유사 구간 카드. forward 1m returns를 반환."""
    sim = match["similarity"]
    start_date = match["start_date"]
    end_date = match["end_date"]

    sim_color = "#34d399" if sim >= 70 else "#fbbf24" if sim >= 50 else "#9ca3af"

    period_ret = get_asset_returns_for_period(start_date, end_date)
    fwd_1w = get_forward_returns(end_date, 5)
    fwd_1m = get_forward_returns(end_date, 21)
    fwd_1q = get_forward_returns(end_date, 63)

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

    explanation = explain_similarity(match)
    if explanation:
        st.markdown(
            f'<div style="font-size:0.8rem;color:#9ca3af;padding:0.3rem 0.5rem;margin-bottom:0.3rem;">'
            f'{explanation}</div>',
            unsafe_allow_html=True,
        )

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
            labels=names, values=values,
            marker=dict(colors=colors),
            textinfo="percent",
            textfont=dict(color="#ffffff", size=12, family="Pretendard"),
            hole=0.4, insidetextorientation="horizontal",
        ))
        fig.update_layout(
            height=160, margin=dict(l=0, r=0, t=0, b=0),
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#d1d5db"),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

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

    return fwd_1m


def _render_combined_recommendation(
    all_fwd: list[tuple[float, dict[str, dict]]],
) -> tuple[dict[str, float], dict[str, float]]:
    """유사도 가중 종합 추천 포트폴리오. (allocation, weighted_returns) 반환."""
    st.divider()
    st.markdown(
        '<div style="font-size:1.05rem;font-weight:700;color:#d1d5db;margin-bottom:0.6rem;">'
        '종합 추천 포트폴리오 (유사도 가중 평균)</div>',
        unsafe_allow_html=True,
    )

    # 유사도를 가중치로 사용
    weighted_returns: dict[str, float] = {aid: 0.0 for aid in ASSETS}
    total_weight = 0.0

    weight_info = []
    for sim, fwd in all_fwd:
        w = max(sim, 0)  # 유사도 % 자체를 가중치로
        total_weight += w
        weight_info.append(f"{sim:.0f}%")
        for asset_id in ASSETS:
            ret = fwd.get(asset_id, {}).get("return_pct")
            if ret is not None:
                weighted_returns[asset_id] += ret * w

    if total_weight > 0:
        for k in weighted_returns:
            weighted_returns[k] /= total_weight

    # 가중 평균 수익률 → 포트폴리오 비중
    fwd_for_alloc = {k: {"return_pct": round(v, 2)} for k, v in weighted_returns.items()}
    allocation = _calc_suggested_allocation(fwd_for_alloc)

    st.markdown(
        f'<div style="font-size:0.78rem;color:#9ca3af;margin-bottom:0.5rem;">'
        f'가중치: 유사도 ({", ".join(weight_info)}) 기준</div>',
        unsafe_allow_html=True,
    )

    col_pie, col_detail = st.columns([1.5, 2])

    with col_pie:
        names = [ASSETS[k]["name"] for k in allocation]
        values = list(allocation.values())
        colors = [ASSET_COLORS.get(k, "#9ca3af") for k in allocation]

        fig = go.Figure(go.Pie(
            labels=names, values=values,
            marker=dict(colors=colors),
            textinfo="percent",
            textfont=dict(color="#ffffff", size=13, family="Pretendard"),
            hole=0.4, insidetextorientation="horizontal",
        ))
        fig.update_layout(
            height=200, margin=dict(l=0, r=0, t=0, b=0),
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#d1d5db"),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with col_detail:
        # 비중 + 가중 평균 예상 수익률
        rows_html = ""
        for asset_id, pct in allocation.items():
            name = ASSETS[asset_id]["name"]
            color = ASSET_COLORS.get(asset_id, "#9ca3af")
            avg_ret = weighted_returns.get(asset_id, 0)
            ret_color = "#34d399" if avg_ret > 0 else "#f87171" if avg_ret < 0 else "#9ca3af"
            rows_html += (
                f'<div style="display:flex;align-items:center;gap:0.5rem;'
                f'font-size:0.85rem;padding:0.25rem 0;border-bottom:1px solid #2a2e37;">'
                f'<span style="width:14px;height:14px;border-radius:3px;'
                f'background:{color};flex-shrink:0;"></span>'
                f'<span style="color:#d1d5db;flex:1;">{name}</span>'
                f'<span style="color:#d1d5db;font-weight:700;width:50px;text-align:right;">{pct:.1f}%</span>'
                f'<span style="color:{ret_color};font-size:0.78rem;width:60px;text-align:right;">'
                f'({avg_ret:+.1f}%)</span>'
                f'</div>'
            )
        st.markdown(
            f'<div style="background:#111111;border:1px solid #4b5563;border-radius:10px;padding:0.8rem 1rem;">'
            f'<div style="font-size:0.7rem;color:#9ca3af;margin-bottom:0.4rem;">'
            f'비중 / (가중평균 예상수익률)</div>'
            f'{rows_html}</div>',
            unsafe_allow_html=True,
        )

    return allocation, weighted_returns


def _render_chatbot(
    similar_matches: list,
    combined_alloc: dict | None,
    weighted_returns: dict | None,
) -> None:
    """분석 데이터 기반 Q&A 챗봇."""
    st.divider()
    st.markdown(
        '<div style="font-size:1.05rem;font-weight:700;color:#d1d5db;margin-bottom:0.5rem;">'
        'Q&A</div>',
        unsafe_allow_html=True,
    )

    # 대화 기록
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # 입력
    user_input = st.text_input(
        "분석 데이터에 대해 질문하세요",
        placeholder="예: 추천 포트폴리오는? / 금에 투자해도 될까? / 현재 국면은?",
        key="chatbot_input",
        label_visibility="collapsed",
    )

    if user_input:
        # 국면분석 데이터 로드 (캐시됨)
        try:
            from macro.data_loader import load_all_macro_data
            from macro.macro_engine import calculate_axis_scores, calculate_macro_score, determine_regime
            from macro.allocation_engine import recommend_allocation, calculate_asset_scores

            macro_data = load_all_macro_data()
            axis_scores = calculate_axis_scores(macro_data)
            macro_score = calculate_macro_score(axis_scores)
            regime = determine_regime(macro_score, axis_scores, macro_data, 21)
            asset_scores = calculate_asset_scores(axis_scores)
            regime_alloc = recommend_allocation(asset_scores)
        except Exception:
            axis_scores = None
            macro_score = None
            regime = None
            regime_alloc = None

        response = answer_question(
            user_input,
            macro_score=macro_score,
            axis_scores=axis_scores,
            regime=regime,
            allocation=regime_alloc,
            similar_matches=similar_matches,
            combined_alloc=combined_alloc,
            weighted_returns=weighted_returns,
        )

        st.session_state.chat_history.append(("Q", user_input))
        st.session_state.chat_history.append(("A", response))

    # 대화 표시 (최근 10개)
    for role, msg in st.session_state.chat_history[-10:]:
        if role == "Q":
            st.markdown(
                f'<div style="background:#1a1a2e;border-radius:8px;padding:0.5rem 0.8rem;'
                f'margin:0.3rem 0;font-size:0.85rem;color:#d1d5db;">'
                f'{msg}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div style="background:#111111;border:1px solid #4b5563;border-radius:8px;'
                f'padding:0.5rem 0.8rem;margin:0.3rem 0;font-size:0.85rem;color:#d1d5db;'
                f'white-space:pre-wrap;">{msg}</div>',
                unsafe_allow_html=True,
            )


def _f(val) -> str:
    if val is None:
        return "N/A"
    return f"{val:+.1f}%"

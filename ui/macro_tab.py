from __future__ import annotations

# Design Ref: S3.5 -- Macro Strategy OS 탭 UI

import plotly.graph_objects as go
import streamlit as st

from macro.allocation_engine import (
    calculate_asset_scores,
    generate_explanation,
    recommend_allocation,
)
from macro.config import (
    ASSETS,
    ASSET_COLORS,
    AXIS_COLORS,
    AXIS_NAMES,
    REGIME_COLORS,
    RISK_PROFILE_NAMES,
    TREND_PERIODS,
)
from macro.data_loader import is_fred_connected, load_all_macro_data
from macro.macro_engine import (
    calculate_axis_scores,
    calculate_macro_score,
    determine_regime,
    get_indicator_latest,
    get_indicator_trends,
    interpret_macro_score,
)
from ui.styles import PLOTLY_LAYOUT, TOUCH_CONFIG


def render_macro_tab() -> None:
    """국면분석 탭 전체 렌더링."""
    if not is_fred_connected():
        st.info("FRED API 키 미설정. yfinance 프록시 데이터로 표시합니다. "
                "정확한 분석을 위해 Streamlit Cloud > Settings > Secrets에 아래를 추가하세요:\n\n"
                '`FRED_API_KEY = "your_key_here"`')

    # 설정 바 (폼 기반)
    trend_label, risk_profile, submitted = _render_settings_bar()

    if not submitted:
        st.info("설정을 선택한 뒤 **분석 실행** 버튼을 눌러주세요.")
        return

    trend_days = TREND_PERIODS[trend_label]

    # 데이터 로드
    with st.spinner("거시지표 로딩 중..."):
        macro_data = load_all_macro_data()

    # 엔진 계산
    axis_scores = calculate_axis_scores(macro_data)
    macro_score = calculate_macro_score(axis_scores)
    regime = determine_regime(macro_score, axis_scores, macro_data, trend_days)
    asset_scores = calculate_asset_scores(axis_scores)
    allocation = recommend_allocation(asset_scores, risk_profile)
    explanation = generate_explanation(regime, axis_scores, allocation, risk_profile)
    latest_values = get_indicator_latest(macro_data)
    trends = get_indicator_trends(macro_data, trend_days)

    # 렌더링
    _render_macro_score_card(macro_score, regime)
    _render_regime_probabilities(regime)
    _render_axis_cards(axis_scores, latest_values, trends)
    _render_asset_scores_chart(asset_scores)
    _render_portfolio_recommendation(allocation)
    _render_explanation(explanation)
    _render_disclaimer()


def _render_settings_bar() -> tuple[str, str, bool]:
    """상단 설정: 추세 기간 / 리스크 성향. (폼 기반)"""
    with st.form(key="macro_form"):
        c1, c2 = st.columns([2, 2])
        with c1:
            trend_label = st.selectbox(
                "분석 기간",
                list(TREND_PERIODS.keys()),
                index=1,
            )
        with c2:
            risk_key = st.selectbox(
                "리스크 성향",
                list(RISK_PROFILE_NAMES.keys()),
                index=1,
                format_func=lambda k: RISK_PROFILE_NAMES[k],
            )
        submitted = st.form_submit_button("분석 실행", use_container_width=True, type="primary")
    return trend_label, risk_key, submitted


def _render_macro_score_card(score: float, regime: dict) -> None:
    """Macro Score + 국면 이름 + 해석."""
    primary = regime["primary"]
    label = regime.get("label", primary)
    color = REGIME_COLORS.get(primary, "#d1d5db")
    interpretation = interpret_macro_score(score)
    pct = min(max(score, 0), 100)

    st.markdown(f"""
    <div style="background:#111111;border:1px solid #4b5563;border-radius:10px;
                padding:1.2rem 1.5rem;margin-bottom:1rem;position:relative;overflow:hidden;">
        <div style="position:absolute;top:0;left:0;right:0;height:4px;background:{color};"></div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.6rem;">
            <span style="font-size:0.75rem;color:#9ca3af;text-transform:uppercase;letter-spacing:0.05em;font-weight:600;">
                Macro Score
            </span>
            <span style="font-size:0.9rem;font-weight:600;color:{color};">{label}</span>
        </div>
        <div style="font-size:2rem;font-weight:700;color:#d1d5db;margin-bottom:0.4rem;">
            {score:.0f} <span style="font-size:1rem;color:#9ca3af;">/ 100</span>
        </div>
        <div style="background:#1a1a2e;border-radius:4px;height:8px;margin-bottom:0.5rem;">
            <div style="background:{color};width:{pct}%;height:100%;border-radius:4px;"></div>
        </div>
        <div style="font-size:0.82rem;color:#9ca3af;">{interpretation}</div>
    </div>
    """, unsafe_allow_html=True)


def _render_regime_probabilities(regime: dict) -> None:
    """5단계 확률 + 드라이버."""
    probs = regime["probabilities"]
    drivers = regime.get("drivers", [])

    bars_html = ""
    for name, prob in probs.items():
        color = REGIME_COLORS.get(name, "#9ca3af")
        w = max(prob, 2)
        bars_html += (
            f'<div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:0.3rem;">'
            f'<span style="width:110px;font-size:0.75rem;color:#9ca3af;text-align:right;">{name}</span>'
            f'<div style="flex:1;background:#1a1a2e;border-radius:3px;height:18px;">'
            f'<div style="background:{color};width:{w}%;height:100%;border-radius:3px;'
            f'display:flex;align-items:center;padding-left:6px;">'
            f'<span style="font-size:0.7rem;color:#fff;font-weight:600;">{prob:.0f}%</span>'
            f'</div></div></div>'
        )

    drivers_html = ""
    for d in drivers:
        drivers_html += f'<div style="font-size:0.78rem;color:#9ca3af;margin-top:0.2rem;">- {d}</div>'

    st.markdown(f"""
    <div style="background:#111111;border:1px solid #4b5563;border-radius:10px;
                padding:1rem 1.2rem;margin-bottom:1rem;">
        <div style="font-size:0.75rem;color:#9ca3af;text-transform:uppercase;letter-spacing:0.05em;
                    font-weight:600;margin-bottom:0.6rem;">국면 확률 분포</div>
        {bars_html}
        <div style="margin-top:0.5rem;border-top:1px solid #2a2e37;padding-top:0.5rem;">
            <div style="font-size:0.72rem;color:#6b7280;margin-bottom:0.2rem;">핵심 드라이버</div>
            {drivers_html}
        </div>
    </div>
    """, unsafe_allow_html=True)


def _render_axis_cards(
    axis_scores: dict[str, float],
    latest_values: dict[str, float | None],
    trends: dict[str, dict],
) -> None:
    """4축 지표 카드 (2x2)."""
    from macro.config import MACRO_INDICATORS

    axes = list(MACRO_INDICATORS.keys())
    cols = st.columns(2)

    for i, axis in enumerate(axes):
        with cols[i % 2]:
            name = AXIS_NAMES[axis]
            score = axis_scores.get(axis, 50)
            color = AXIS_COLORS.get(axis, "#9ca3af")

            indicators = MACRO_INDICATORS[axis]
            details_html = ""
            for ind_id, meta in indicators.items():
                val = latest_values.get(ind_id)
                trend = trends.get(ind_id, {})
                direction = trend.get("direction", "flat")
                arrow = {"up": "^", "down": "v", "flat": "-"}.get(direction, "-")
                arrow_color = {"up": "#34d399", "down": "#f87171", "flat": "#9ca3af"}.get(direction, "#9ca3af")
                val_str = f"{val:.1f}" if val is not None else "N/A"
                details_html += (
                    f'<div style="display:flex;justify-content:space-between;font-size:0.75rem;margin-top:0.2rem;">'
                    f'<span style="color:#9ca3af;">{meta["name"]}</span>'
                    f'<span><span style="color:#d1d5db;">{val_str}</span>'
                    f' <span style="color:{arrow_color};font-weight:700;">{arrow}</span></span></div>'
                )

            st.markdown(f"""
            <div style="background:#111111;border:1px solid #4b5563;border-radius:10px;
                        padding:0.8rem 1rem;margin-bottom:0.6rem;position:relative;overflow:hidden;">
                <div style="position:absolute;top:0;left:0;right:0;height:3px;background:{color};"></div>
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-size:0.75rem;color:#9ca3af;font-weight:600;">{name}</span>
                    <span style="font-size:1.3rem;font-weight:700;color:{color};">{score:.0f}</span>
                </div>
                {details_html}
            </div>
            """, unsafe_allow_html=True)


def _render_asset_scores_chart(asset_scores: dict[str, float]) -> None:
    """6자산 수평 바 차트."""
    names = [ASSETS[k]["name"] for k in asset_scores]
    scores = list(asset_scores.values())
    colors = [ASSET_COLORS.get(k, "#9ca3af") for k in asset_scores]

    fig = go.Figure(go.Bar(
        x=scores,
        y=names,
        orientation="h",
        marker_color=colors,
        text=[f"{s:.0f}" for s in scores],
        textposition="outside",
        textfont=dict(color="#d1d5db", size=12),
    ))

    fig.update_layout(
        title=dict(text="자산별 환경 점수", font=dict(size=14, color="#d1d5db")),
        xaxis=dict(range=[0, 110], title="점수", gridcolor="rgba(255,255,255,0.08)", tickfont=dict(color="#d1d5db")),
        yaxis=dict(autorange="reversed", tickfont=dict(color="#d1d5db")),
        height=280,
        margin=dict(l=80, r=40, t=40, b=30),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#111111",
        font=dict(color="#d1d5db"),
    )

    st.plotly_chart(fig, use_container_width=True, config=TOUCH_CONFIG)


def _render_portfolio_recommendation(allocation: dict[str, float]) -> None:
    """파이 차트 + 비중 테이블."""
    names = [ASSETS[k]["name"] for k in allocation]
    values = list(allocation.values())
    colors = [ASSET_COLORS.get(k, "#9ca3af") for k in allocation]

    c1, c2 = st.columns([1, 1])

    with c1:
        fig = go.Figure(go.Pie(
            labels=names,
            values=values,
            marker=dict(colors=colors),
            textinfo="label+percent",
            textfont=dict(color="#d1d5db", size=11),
            hole=0.4,
        ))
        fig.update_layout(
            title=dict(text="추천 포트폴리오", font=dict(size=14, color="#d1d5db")),
            height=300,
            margin=dict(l=20, r=20, t=40, b=20),
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#d1d5db"),
        )
        st.plotly_chart(fig, use_container_width=True, config=TOUCH_CONFIG)

    with c2:
        import pandas as pd
        rows = [{"자산": ASSETS[k]["name"], "비중": f"{v:.1f}%"} for k, v in allocation.items()]
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)


def _render_explanation(text: str) -> None:
    """자연어 해석."""
    st.markdown(f"""
    <div style="background:#111111;border:1px solid #4b5563;border-radius:10px;
                padding:1rem 1.2rem;margin:0.8rem 0;">
        <div style="font-size:0.75rem;color:#9ca3af;text-transform:uppercase;letter-spacing:0.05em;
                    font-weight:600;margin-bottom:0.4rem;">분석 해석</div>
        <div style="font-size:0.85rem;color:#d1d5db;line-height:1.6;">{text}</div>
    </div>
    """, unsafe_allow_html=True)


def _render_disclaimer() -> None:
    """면책 문구."""
    st.markdown(
        '<div style="font-size:0.65rem;color:#6b7280;text-align:center;margin-top:1.5rem;">'
        '본 분석은 참고용이며 투자 조언이 아닙니다. 투자 결정은 본인의 판단과 책임 하에 이루어져야 합니다.'
        '</div>',
        unsafe_allow_html=True,
    )

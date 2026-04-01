from __future__ import annotations

import streamlit as st

# ── 전략별 고정 색상 팔레트 ──
STRATEGY_COLORS: dict[str, str] = {
    "dca_weekly": "#2196F3",
    "dca_monthly": "#1976D2",
    "lump_sum": "#00BCD4",
    "dip_buying": "#FF9800",
    "momentum": "#9C27B0",
    "value_avg": "#4CAF50",
    "breakout_trend": "#E91E63",
    "donchian_trend": "#F44336",
}

BENCHMARK_COLOR = "#616161"

RISK_COLORS: dict[str, str] = {
    "낮음": "#4CAF50",
    "중간": "#FF9800",
    "높음": "#F44336",
}

# ── Plotly 차트 레이아웃 ──
PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#1e222a",
    font=dict(color="#d1d5db", family="Pretendard, -apple-system, sans-serif", size=12),
    xaxis=dict(
        gridcolor="rgba(55,65,81,0.5)",
        zerolinecolor="rgba(55,65,81,0.7)",
        tickfont=dict(size=11),
    ),
    yaxis=dict(
        gridcolor="rgba(55,65,81,0.5)",
        zerolinecolor="rgba(55,65,81,0.7)",
        tickfont=dict(size=11),
    ),
    hoverlabel=dict(
        bgcolor="#1e222a",
        bordercolor="#374151",
        font_size=13,
        font_color="#e5e7eb",
    ),
)

LEGEND_STYLE = dict(
    bgcolor="rgba(0,0,0,0)",
    font=dict(color="#d1d5db", size=12),
    orientation="h",
    yanchor="bottom",
    y=1.02,
    xanchor="right",
    x=1,
)


def inject_custom_css() -> None:
    """다크 금융 대시보드 CSS (밝은 톤 조정)."""
    st.markdown("""
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');

    .stApp {
        background: #1a1d23;
        color: #e5e7eb;
        font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* ── 사이드바 ── */
    section[data-testid="stSidebar"] {
        background: #21252b;
        border-right: 1px solid #333842;
    }
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: #f3f4f6;
    }
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown strong {
        color: #e5e7eb !important;
    }
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #d1d5db !important;
        font-size: 0.85rem !important;
    }
    section[data-testid="stSidebar"] .stCheckbox label span {
        color: #e5e7eb !important;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #9ca3af !important;
        font-size: 0.75rem !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        font-weight: 600;
    }

    /* ── 메인 헤더 ── */
    .main-header {
        background: #21252b;
        padding: 1.2rem 1.5rem;
        border-radius: 10px;
        border: 1px solid #333842;
        margin-bottom: 1rem;
    }
    .main-header h1 {
        font-size: 1.5rem;
        font-weight: 700;
        color: #f3f4f6;
        margin: 0;
    }
    .main-header .header-sub {
        color: #9ca3af;
        margin: 0.2rem 0 0 0;
        font-size: 0.85rem;
    }

    /* ── KPI 카드 ── */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 0.75rem;
        margin-bottom: 1rem;
    }
    .kpi-card {
        background: #21252b;
        border: 1px solid #333842;
        border-radius: 10px;
        padding: 0.9rem 1rem;
        position: relative;
        overflow: hidden;
    }
    .kpi-label {
        font-size: 0.7rem;
        color: #9ca3af;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
        margin-bottom: 0.3rem;
    }
    .kpi-value {
        font-size: 1.35rem;
        font-weight: 700;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #9ca3af;
        margin-top: 0.25rem;
    }
    .kpi-positive { color: #34d399; }
    .kpi-negative { color: #f87171; }
    .kpi-neutral  { color: #e5e7eb; }

    /* ── 전략 칩 ── */
    .chip-container {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-bottom: 0.8rem;
    }
    .strategy-chip {
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        padding: 0.25rem 0.65rem;
        border-radius: 14px;
        font-size: 0.78rem;
        font-weight: 500;
        border: 1px solid;
        background: rgba(0,0,0,0.15);
    }
    .chip-dot {
        width: 6px;
        height: 6px;
        border-radius: 50%;
        display: inline-block;
    }

    /* ── 섹션 헤더 ── */
    .section-header {
        font-size: 1rem;
        font-weight: 600;
        color: #f3f4f6;
        padding: 0.5rem 0 0.3rem 0;
        border-bottom: 1px solid #333842;
        margin: 1rem 0 0.6rem 0;
    }

    /* ── Streamlit 요소 보정 ── */
    div[data-testid="stExpander"] {
        background: #21252b;
        border: 1px solid #333842;
        border-radius: 8px;
    }
    .stPlotlyChart {
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid #333842;
    }
    hr { border-color: #333842; }

    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #1a1d23; }
    ::-webkit-scrollbar-thumb { background: #4b5563; border-radius: 3px; }

    #MainMenu { visibility: hidden; }
    header[data-testid="stHeader"] { background: #1a1d23; }
    footer { visibility: hidden; }
    </style>
    """, unsafe_allow_html=True)


def render_header(ticker_name: str, period_str: str) -> None:
    """메인 헤더."""
    st.markdown(
        f'<div class="main-header">'
        f'<h1>Backtesting Board</h1>'
        f'<p class="header-sub">{ticker_name} &middot; {period_str}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_kpi_cards(results: list) -> None:
    """KPI 요약 카드 그리드."""
    if not results:
        return

    cards_html = ""
    for r in results:
        ret_cls = "kpi-positive" if r.cumulative_return > 0 else "kpi-negative"
        cagr_cls = "kpi-positive" if r.cagr > 0 else "kpi-negative"
        color = STRATEGY_COLORS.get(r.strategy_id, "#9ca3af")
        mdd_display = f"-{r.mdd:.1f}" if r.mdd > 0 else f"{r.mdd:.1f}"

        cards_html += (
            f'<div class="kpi-card">'
            f'<div style="position:absolute;top:0;left:0;right:0;height:3px;'
            f'background:{color};border-radius:10px 10px 0 0;"></div>'
            f'<div class="kpi-label">{r.strategy_name}</div>'
            f'<div class="kpi-value {ret_cls}">{r.cumulative_return:+.1f}%</div>'
            f'<div class="kpi-sub">'
            f'CAGR <span class="{cagr_cls}">{r.cagr:+.1f}%</span>'
            f' &middot; MDD <span class="kpi-negative">{mdd_display}%</span>'
            f'</div>'
            f'</div>'
        )

    st.markdown(f'<div class="kpi-grid">{cards_html}</div>', unsafe_allow_html=True)


def render_strategy_chips(selected_ids: list[str], strategies: dict) -> None:
    """선택된 전략을 칩/태그로 표시."""
    if not selected_ids:
        return

    chips_html = ""
    for sid in selected_ids:
        name = strategies[sid].name if sid in strategies else sid
        color = STRATEGY_COLORS.get(sid, "#9ca3af")
        chips_html += (
            f'<span class="strategy-chip" style="color:{color};border-color:{color};">'
            f'<span class="chip-dot" style="background:{color};"></span>'
            f'{name}</span>'
        )

    st.markdown(f'<div class="chip-container">{chips_html}</div>', unsafe_allow_html=True)


def render_section_header(icon: str, title: str) -> None:
    """섹션 구분 헤더."""
    st.markdown(
        f'<div class="section-header">{icon} {title}</div>',
        unsafe_allow_html=True,
    )

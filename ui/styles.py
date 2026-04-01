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

# ── Plotly 다크 차트 레이아웃 ──
PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#0d1117",
    font=dict(color="#c9d1d9", family="Pretendard, -apple-system, sans-serif", size=12),
    xaxis=dict(
        gridcolor="rgba(48,54,61,0.6)",
        zerolinecolor="rgba(48,54,61,0.8)",
        tickfont=dict(size=11),
    ),
    yaxis=dict(
        gridcolor="rgba(48,54,61,0.6)",
        zerolinecolor="rgba(48,54,61,0.8)",
        tickfont=dict(size=11),
    ),
    hoverlabel=dict(
        bgcolor="#161b22",
        bordercolor="#30363d",
        font_size=13,
        font_color="#c9d1d9",
    ),
)

# 차트 공통 범례 스타일 (개별 차트에서 위치와 합쳐서 사용)
LEGEND_STYLE = dict(
    bgcolor="rgba(0,0,0,0)",
    font=dict(color="#c9d1d9", size=12),
    orientation="h",
    yanchor="bottom",
    y=1.02,
    xanchor="right",
    x=1,
)


def inject_custom_css() -> None:
    """Bloomberg/TradingView 스타일 다크 금융 대시보드 CSS."""
    st.markdown("""
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');

    .stApp {
        background: #0d1117;
        color: #c9d1d9;
        font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* ── 사이드바 ── */
    section[data-testid="stSidebar"] {
        background: #161b22;
        border-right: 1px solid #21262d;
    }
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: #e6edf3;
    }
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #8b949e !important;
        font-size: 0.82rem !important;
    }

    /* ── 메인 헤더 ── */
    .main-header {
        background: #161b22;
        padding: 1.2rem 1.5rem;
        border-radius: 10px;
        border: 1px solid #21262d;
        margin-bottom: 1rem;
    }
    .main-header h1 {
        font-size: 1.5rem;
        font-weight: 700;
        color: #e6edf3;
        margin: 0;
    }
    .main-header .header-sub {
        color: #8b949e;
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
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 10px;
        padding: 0.9rem 1rem;
        position: relative;
        overflow: hidden;
    }
    .kpi-label {
        font-size: 0.7rem;
        color: #8b949e;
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
        color: #8b949e;
        margin-top: 0.25rem;
    }
    .kpi-positive { color: #3fb950; }
    .kpi-negative { color: #f85149; }
    .kpi-neutral  { color: #c9d1d9; }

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
        background: rgba(0,0,0,0.2);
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
        color: #e6edf3;
        padding: 0.5rem 0 0.3rem 0;
        border-bottom: 1px solid #21262d;
        margin: 1rem 0 0.6rem 0;
    }

    /* ── 스타일드 테이블 ── */
    .styled-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        background: #161b22;
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid #21262d;
        font-size: 0.85rem;
    }
    .styled-table thead th {
        background: #0d1117;
        color: #8b949e;
        font-weight: 600;
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        padding: 0.65rem 0.75rem;
        text-align: right;
        border-bottom: 1px solid #21262d;
    }
    .styled-table thead th:first-child {
        text-align: left;
    }
    .styled-table tbody td {
        padding: 0.6rem 0.75rem;
        border-bottom: 1px solid #21262d;
        text-align: right;
        color: #c9d1d9;
    }
    .styled-table tbody td:first-child {
        text-align: left;
        font-weight: 600;
        color: #e6edf3;
    }
    .styled-table tbody tr:last-child td {
        border-bottom: none;
    }
    .styled-table tbody tr:hover {
        background: rgba(56,139,253,0.04);
    }
    .td-positive { color: #3fb950 !important; }
    .td-negative { color: #f85149 !important; }

    /* ── Streamlit 요소 보정 ── */
    .stSelectbox > div > div,
    .stMultiSelect > div > div {
        background-color: #0d1117 !important;
        border-color: #21262d !important;
        color: #c9d1d9 !important;
    }
    div[data-testid="stExpander"] {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 8px;
    }
    .stPlotlyChart {
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid #21262d;
    }
    hr { border-color: #21262d; }

    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #0d1117; }
    ::-webkit-scrollbar-thumb { background: #30363d; border-radius: 3px; }

    #MainMenu { visibility: hidden; }
    header[data-testid="stHeader"] { background: #0d1117; }
    footer { visibility: hidden; }
    </style>
    """, unsafe_allow_html=True)


def render_header(ticker_name: str, period_str: str) -> None:
    """메인 헤더."""
    st.markdown(
        f'<div class="main-header">'
        f'<h1>📊 Backtesting Board</h1>'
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
        color = STRATEGY_COLORS.get(r.strategy_id, "#8b949e")
        # MDD는 양수로 계산됨 (15.3 = -15.3% 낙폭)
        mdd_display = f"-{r.mdd:.1f}" if r.mdd > 0 else f"{r.mdd:.1f}"

        cards_html += (
            f'<div class="kpi-card">'
            f'<div style="position:absolute;top:0;left:0;right:0;height:3px;'
            f'background:{color};border-radius:10px 10px 0 0;"></div>'
            f'<div class="kpi-label">{r.strategy_name}</div>'
            f'<div class="kpi-value {ret_cls}">{r.cumulative_return:+.1f}%</div>'
            f'<div class="kpi-sub">'
            f'CAGR <span class="{cagr_cls}">{r.cagr:+.1f}%</span>'
            f' · MDD <span class="kpi-negative">{mdd_display}%</span>'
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
        color = STRATEGY_COLORS.get(sid, "#8b949e")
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

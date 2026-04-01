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

# ── 리스크 뱃지 색상 ──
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
    legend=dict(
        bgcolor="rgba(0,0,0,0)",
        font=dict(color="#c9d1d9", size=12),
    ),
    hoverlabel=dict(
        bgcolor="#161b22",
        bordercolor="#30363d",
        font_size=13,
        font_color="#c9d1d9",
    ),
)


def inject_custom_css() -> None:
    """Bloomberg/TradingView 스타일 다크 금융 대시보드 CSS."""
    st.markdown("""
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');

    /* ── 전체 배경 ── */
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
        font-weight: 500;
        letter-spacing: 0.02em;
    }

    /* ── 사이드바 섹션 카드 ── */
    .sidebar-section {
        background: #0d1117;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 0.75rem;
    }
    .sidebar-section-title {
        font-size: 0.7rem;
        font-weight: 600;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.6rem;
        display: flex;
        align-items: center;
        gap: 0.4rem;
    }

    /* ── 메인 헤더 ── */
    .main-header {
        background: linear-gradient(135deg, #161b22 0%, #0d1117 100%);
        padding: 1.5rem 1.8rem;
        border-radius: 12px;
        border: 1px solid #21262d;
        margin-bottom: 1.2rem;
    }
    .main-header h1 {
        font-size: 1.6rem;
        font-weight: 700;
        color: #e6edf3;
        margin: 0;
        letter-spacing: -0.01em;
    }
    .main-header .header-sub {
        color: #8b949e;
        margin: 0.25rem 0 0 0;
        font-size: 0.88rem;
    }
    .header-badge {
        display: inline-block;
        background: rgba(56,139,253,0.15);
        color: #58a6ff;
        padding: 0.15rem 0.6rem;
        border-radius: 12px;
        font-size: 0.72rem;
        font-weight: 600;
        margin-left: 0.5rem;
        vertical-align: middle;
    }

    /* ── KPI 카드 ── */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 0.75rem;
        margin-bottom: 1.2rem;
    }
    .kpi-card {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 10px;
        padding: 1rem 1.1rem;
        position: relative;
        overflow: hidden;
        transition: border-color 0.2s;
    }
    .kpi-card:hover {
        border-color: #30363d;
    }
    .kpi-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 3px;
        border-radius: 10px 10px 0 0;
    }
    .kpi-label {
        font-size: 0.7rem;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        font-weight: 600;
        margin-bottom: 0.4rem;
    }
    .kpi-value {
        font-size: 1.4rem;
        font-weight: 700;
        font-feature-settings: 'tnum';
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #8b949e;
        margin-top: 0.35rem;
        font-feature-settings: 'tnum';
    }
    .kpi-positive { color: #3fb950; }
    .kpi-negative { color: #f85149; }
    .kpi-neutral  { color: #c9d1d9; }

    /* ── 전략 카드 ── */
    .strategy-cards {
        display: grid;
        grid-template-columns: 1fr;
        gap: 0.5rem;
    }
    .strategy-card {
        background: #0d1117;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 0.65rem 0.8rem;
        cursor: pointer;
        transition: all 0.2s ease;
        display: flex;
        align-items: center;
        gap: 0.6rem;
    }
    .strategy-card:hover {
        border-color: #388bfd;
        background: rgba(56,139,253,0.04);
    }
    .strategy-card.selected {
        border-color: var(--accent);
        background: color-mix(in srgb, var(--accent) 8%, transparent);
        box-shadow: 0 0 0 1px var(--accent);
    }
    .strategy-card .card-icon {
        font-size: 1.3rem;
        flex-shrink: 0;
        width: 2rem;
        text-align: center;
    }
    .strategy-card .card-body {
        flex: 1;
        min-width: 0;
    }
    .strategy-card .card-name {
        font-size: 0.82rem;
        font-weight: 600;
        color: #e6edf3;
        line-height: 1.3;
    }
    .strategy-card .card-desc {
        font-size: 0.7rem;
        color: #8b949e;
        line-height: 1.3;
        margin-top: 0.1rem;
    }
    .risk-badge {
        font-size: 0.62rem;
        font-weight: 600;
        padding: 0.1rem 0.4rem;
        border-radius: 4px;
        flex-shrink: 0;
    }

    /* ── 카테고리 헤더 ── */
    .category-label {
        font-size: 0.65rem;
        font-weight: 600;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        padding: 0.4rem 0 0.2rem 0.2rem;
        border-bottom: 1px solid #21262d;
        margin-bottom: 0.4rem;
    }

    /* ── 전략 칩/태그 ── */
    .chip-container {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-bottom: 1rem;
    }
    .strategy-chip {
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        padding: 0.3rem 0.7rem;
        border-radius: 16px;
        font-size: 0.78rem;
        font-weight: 500;
        border: 1px solid;
        background: rgba(0,0,0,0.2);
        transition: opacity 0.2s;
    }
    .strategy-chip .chip-dot {
        width: 6px;
        height: 6px;
        border-radius: 50%;
        flex-shrink: 0;
    }

    /* ── 섹션 헤더 ── */
    .section-header {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 1rem;
        font-weight: 600;
        color: #e6edf3;
        padding: 0.6rem 0 0.4rem 0;
        border-bottom: 1px solid #21262d;
        margin: 1.2rem 0 0.8rem 0;
    }
    .section-header .section-icon {
        font-size: 1rem;
    }

    /* ── 데이터 테이블 ── */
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
        letter-spacing: 0.06em;
        padding: 0.7rem 0.8rem;
        text-align: right;
        border-bottom: 1px solid #21262d;
    }
    .styled-table thead th:first-child {
        text-align: left;
    }
    .styled-table tbody td {
        padding: 0.65rem 0.8rem;
        border-bottom: 1px solid #21262d;
        text-align: right;
        font-feature-settings: 'tnum';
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

    /* ── Streamlit 기본 요소 재정의 ── */
    .stSelectbox label, .stMultiSelect label, .stNumberInput label,
    .stDateInput label, .stSlider label, .stCheckbox label {
        color: #8b949e !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
    }

    /* selectbox / input 배경 */
    .stSelectbox > div > div,
    .stMultiSelect > div > div,
    .stNumberInput > div > div > input,
    .stDateInput > div > div > input {
        background-color: #0d1117 !important;
        border-color: #21262d !important;
        color: #c9d1d9 !important;
    }

    div[data-testid="stExpander"] {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 8px;
    }
    div[data-testid="stExpander"] summary {
        color: #c9d1d9;
        font-weight: 500;
    }

    .stDataFrame {
        border-radius: 8px;
        overflow: hidden;
    }

    hr {
        border-color: #21262d;
    }

    .stPlotlyChart {
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid #21262d;
    }

    /* ── 차트 섹션 컨테이너 ── */
    .chart-container {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1rem;
    }

    /* ── divider ── */
    .custom-divider {
        height: 1px;
        background: #21262d;
        margin: 1.5rem 0;
    }

    /* ── 스피너 ── */
    .stSpinner > div {
        border-top-color: #388bfd !important;
    }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }
    ::-webkit-scrollbar-track {
        background: #0d1117;
    }
    ::-webkit-scrollbar-thumb {
        background: #30363d;
        border-radius: 3px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #484f58;
    }

    /* ── 숨기기: Streamlit 기본 요소 ── */
    #MainMenu { visibility: hidden; }
    header[data-testid="stHeader"] { background: #0d1117; }
    footer { visibility: hidden; }
    </style>
    """, unsafe_allow_html=True)


def render_header(ticker_name: str, period_str: str) -> None:
    """메인 헤더: ETF 이름 + 기간 표시."""
    st.markdown(f"""
    <div class="main-header">
        <h1>ETF 투자 전략 백테스팅
            <span class="header-badge">BETA</span>
        </h1>
        <p class="header-sub">{ticker_name} &middot; {period_str}</p>
    </div>
    """, unsafe_allow_html=True)


def render_kpi_cards(results: list) -> None:
    """전략별 KPI 요약 카드 그리드."""
    if not results:
        return

    cards_html = ""
    for r in results:
        ret_cls = "kpi-positive" if r.cumulative_return > 0 else "kpi-negative"
        cagr_cls = "kpi-positive" if r.cagr > 0 else "kpi-negative"
        color = STRATEGY_COLORS.get(r.strategy_id, "#8b949e")

        cards_html += f"""
        <div class="kpi-card" style="--accent:{color};">
            <div style="position:absolute;top:0;left:0;right:0;height:3px;
                        background:{color};border-radius:10px 10px 0 0;"></div>
            <div class="kpi-label">{r.strategy_name}</div>
            <div class="kpi-value {ret_cls}">{r.cumulative_return:+.1f}%</div>
            <div class="kpi-sub">
                CAGR <span class="{cagr_cls}">{r.cagr:+.1f}%</span>
                &nbsp;&middot;&nbsp;
                MDD <span class="kpi-negative">{r.mdd:.1f}%</span>
            </div>
        </div>
        """

    st.markdown(f'<div class="kpi-grid">{cards_html}</div>', unsafe_allow_html=True)


def render_strategy_chips(selected_ids: list[str], strategies: dict) -> None:
    """선택된 전략을 칩/태그로 표시."""
    if not selected_ids:
        return

    chips_html = ""
    for sid in selected_ids:
        name = strategies[sid].name if sid in strategies else sid
        color = STRATEGY_COLORS.get(sid, "#8b949e")
        chips_html += f"""
        <span class="strategy-chip" style="color:{color}; border-color:color-mix(in srgb, {color} 40%, transparent);">
            <span class="chip-dot" style="background:{color};"></span>
            {name}
        </span>"""

    st.markdown(f'<div class="chip-container">{chips_html}</div>', unsafe_allow_html=True)


def render_section_header(icon: str, title: str) -> None:
    """섹션 구분 헤더."""
    st.markdown(
        f'<div class="section-header">'
        f'<span class="section-icon">{icon}</span>{title}</div>',
        unsafe_allow_html=True,
    )

from __future__ import annotations

import streamlit as st

# ── 전략별 고정 색상 팔레트 (밝은 톤) ──
STRATEGY_COLORS: dict[str, str] = {
    "dca_weekly": "#38bdf8",
    "dca_monthly": "#7dd3fc",
    "lump_sum": "#22d3ee",
    "dip_buying": "#fbbf24",
    "momentum": "#67e8f9",
    "value_avg": "#34d399",
    "breakout_trend": "#fb7185",
    "donchian_trend": "#f87171",
}

BENCHMARK_COLOR = "#9ca3af"

RISK_COLORS: dict[str, str] = {
    "낮음": "#4CAF50",
    "중간": "#FF9800",
    "높음": "#F44336",
}

# ── Plotly 차트 레이아웃 ──
PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#111111",
    font=dict(color="#d1d5db", family="Pretendard, -apple-system, sans-serif", size=12),
    xaxis=dict(
        gridcolor="rgba(255,255,255,0.08)",
        zerolinecolor="rgba(255,255,255,0.12)",
        tickfont=dict(size=11, color="#d1d5db"),
    ),
    yaxis=dict(
        gridcolor="rgba(255,255,255,0.08)",
        zerolinecolor="rgba(255,255,255,0.12)",
        tickfont=dict(size=11, color="#d1d5db"),
    ),
    hoverlabel=dict(
        bgcolor="#363b44",
        bordercolor="#4b5563",
        font_size=13,
        font_color="#d1d5db",
    ),
)

# 터치 디바이스: 드래그=이동, 핀치=줌
TOUCH_CONFIG = dict(
    scrollZoom=True,
    displayModeBar=False,
    doubleClick="reset",
)


def inject_pinch_zoom_js() -> None:
    """모든 Plotly 차트에 터치 핀치 줌을 활성화하는 JS 주입."""
    import streamlit.components.v1 as components
    components.html("""
    <script>
    (function() {
        function enablePinchZoom() {
            const plots = window.parent.document.querySelectorAll('.js-plotly-plot');
            plots.forEach(function(plot) {
                if (plot._pinchEnabled) return;
                plot._pinchEnabled = true;

                let startDist = 0;
                let startRange = null;

                plot.addEventListener('touchstart', function(e) {
                    if (e.touches.length === 2) {
                        e.preventDefault();
                        const dx = e.touches[0].clientX - e.touches[1].clientX;
                        const dy = e.touches[0].clientY - e.touches[1].clientY;
                        startDist = Math.sqrt(dx*dx + dy*dy);
                        try {
                            const layout = plot._fullLayout || plot.layout;
                            startRange = {
                                x: layout.xaxis.range ? [...layout.xaxis.range] : null,
                                y: layout.yaxis.range ? [...layout.yaxis.range] : null
                            };
                        } catch(err) { startRange = null; }
                    }
                }, {passive: false});

                plot.addEventListener('touchmove', function(e) {
                    if (e.touches.length === 2 && startRange) {
                        e.preventDefault();
                        const dx = e.touches[0].clientX - e.touches[1].clientX;
                        const dy = e.touches[0].clientY - e.touches[1].clientY;
                        const curDist = Math.sqrt(dx*dx + dy*dy);
                        const scale = startDist / curDist;

                        const update = {};
                        if (startRange.x) {
                            const mid = (startRange.x[0] + startRange.x[1]) / 2;
                            const half = (startRange.x[1] - startRange.x[0]) / 2 * scale;
                            update['xaxis.range'] = [mid - half, mid + half];
                        }
                        if (startRange.y) {
                            const mid = (startRange.y[0] + startRange.y[1]) / 2;
                            const half = (startRange.y[1] - startRange.y[0]) / 2 * scale;
                            update['yaxis.range'] = [mid - half, mid + half];
                        }
                        try { Plotly.relayout(plot, update); } catch(err) {}
                    }
                }, {passive: false});
            });
        }

        // 차트 로딩 후 반복 시도
        let tries = 0;
        const interval = setInterval(function() {
            enablePinchZoom();
            tries++;
            if (tries > 20) clearInterval(interval);
        }, 1000);
    })();
    </script>
    """, height=0)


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
    """금융 대시보드 CSS."""
    st.markdown("""
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');

    .stApp {
        background: #000000;
        color: #d1d5db;
        font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* ── 사이드바 숨김 ── */
    section[data-testid="stSidebar"] { display: none; }
    button[data-testid="stSidebarCollapsedControl"] { display: none; }

    /* ── 보드 타이틀 ── */
    .board-title {
        font-size: 1.6rem;
        font-weight: 700;
        color: #d1d5db;
        padding: 0 0 0.3rem 0;
        margin-top: -1rem;
        letter-spacing: -0.01em;
    }

    /* ── 글로벌 텍스트 흰색 ── */
    .stMarkdown, .stMarkdown p, .stMarkdown h1, .stMarkdown h2,
    .stMarkdown h3, .stMarkdown h4, .stMarkdown strong, .stMarkdown span,
    .stMarkdown li, .stMarkdown label {
        color: #d1d5db !important;
    }
    [data-testid="stWidgetLabel"] p {
        color: #d1d5db !important;
        font-size: 0.85rem !important;
    }
    [data-testid="stCaptionContainer"] p {
        color: #d1d5db !important;
    }
    .stCheckbox label span,
    .stCheckbox label p,
    .stCheckbox span,
    [data-baseweb="checkbox"] span,
    [data-baseweb="checkbox"] p {
        color: #d1d5db !important;
        background-color: transparent !important;
        background: transparent !important;
    }
    .stCheckbox,
    .stCheckbox *,
    .stCheckbox label,
    .stCheckbox label *,
    [data-baseweb="checkbox"],
    [data-baseweb="checkbox"] *,
    [data-testid="stCheckbox"],
    [data-testid="stCheckbox"] * {
        background-color: transparent !important;
        background: transparent !important;
    }
    /* 체크박스 박스 자체만 색 허용 */
    [role="checkbox"],
    [role="checkbox"][aria-checked="true"] {
        background-color: #1a1a2e !important;
    }
    [role="checkbox"][aria-checked="true"] {
        background-color: #0891b2 !important;
    }
    /* ── 탭 스타일 ── */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background: transparent;
        border-bottom: none;
    }
    .stTabs [data-baseweb="tab"] {
        color: #9ca3af;
        font-size: 1.15rem;
        font-weight: 600;
        padding: 0.7rem 1.5rem;
        border: 2px solid #4b5563;
        border-bottom: none;
        border-radius: 12px 12px 0 0;
        background: #000000;
        margin-right: 4px;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #34d399;
    }
    .stTabs [aria-selected="true"] {
        color: #34d399 !important;
        background: #111111 !important;
        border-color: #34d399 !important;
        border-bottom: 2px solid #363b44 !important;
        position: relative;
        z-index: 1;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none;
    }
    .stTabs [data-baseweb="tab-border"] {
        display: none;
    }
    .stTabs [data-baseweb="tab-panel"] {
        background: #111111;
        border: 2px solid #34d399;
        border-top: none;
        border-radius: 0 12px 12px 12px;
        padding: 1.2rem;
        margin-top: -2px;
    }

    /* ── KPI 카드 ── */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 0.75rem;
        margin-bottom: 1rem;
    }
    .kpi-card {
        background: #111111;
        border: 1px solid #4b5563;
        border-radius: 10px;
        padding: 0.9rem 1rem;
        position: relative;
        overflow: hidden;
    }
    .kpi-label {
        font-size: 0.7rem;
        color: #d1d5db;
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
        color: #d1d5db;
        margin-top: 0.25rem;
    }
    .kpi-positive { color: #34d399; }
    .kpi-negative { color: #f87171; }
    .kpi-neutral  { color: #d1d5db; }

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
        background: rgba(255,255,255,0.05);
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
        color: #d1d5db;
        padding: 0.5rem 0 0.3rem 0;
        border-bottom: 1px solid #4b5563;
        margin: 1rem 0 0.6rem 0;
    }

    /* ── 모든 입력 요소: 검은 배경 + 회색 테두리 + 흰 글자 + 절반 높이 ── */
    .stSelectbox, .stDateInput, .stNumberInput {
        max-width: 100% !important;
        width: 100% !important;
    }
    /* 셀렉트박스 */
    .stSelectbox > div > div,
    .stSelectbox > div > div > div {
        background-color: #000000 !important;
        border-color: #4b5563 !important;
        color: #e5e7eb !important;
        -webkit-text-fill-color: #e5e7eb !important;
        min-height: 34px !important;
        height: 34px !important;
        padding: 0 8px !important;
        font-size: 0.85rem !important;
        line-height: 34px !important;
    }
    .stSelectbox svg { fill: #4b5563 !important; }

    /* 숫자 입력 - 텍스트만 밝게, 테두리/버튼은 어둡게 */
    .stNumberInput input,
    .stNumberInput > div > div > input,
    .stNumberInput [data-baseweb="input"] input,
    [data-testid="stNumberInput"] input {
        background-color: #000000 !important;
        border-color: #4b5563 !important;
        color: #e5e7eb !important;
        -webkit-text-fill-color: #e5e7eb !important;
        min-height: 26px !important;
        height: 26px !important;
        padding: 0 6px !important;
        font-size: 0.72rem !important;
    }
    .stNumberInput > div > div,
    .stNumberInput > div > div > div {
        background-color: #000000 !important;
        border-color: #4b5563 !important;
    }
    .stNumberInput [data-testid="stNumberInputContainer"] {
        background-color: #000000 !important;
    }
    .stNumberInput > div > div > div > button {
        background-color: #000000 !important;
        border-color: #4b5563 !important;
        color: #4b5563 !important;
        height: 13px !important;
        min-height: 13px !important;
    }
    .stNumberInput > div > div > div > button svg {
        fill: #4b5563 !important;
        width: 10px !important;
        height: 10px !important;
    }

    /* 날짜 입력 - 텍스트만 밝게 */
    .stDateInput > div > div {
        background-color: #000000 !important;
        border-color: #4b5563 !important;
    }
    .stDateInput input,
    .stDateInput > div > div > input,
    .stDateInput [data-baseweb="input"] input,
    [data-testid="stDateInput"] input {
        background-color: #000000 !important;
        border-color: #4b5563 !important;
        color: #e5e7eb !important;
        -webkit-text-fill-color: #e5e7eb !important;
        min-height: 26px !important;
        height: 26px !important;
        padding: 0 6px !important;
        font-size: 0.72rem !important;
    }
    .stDateInput input::placeholder,
    .stDateInput [data-baseweb="input"] input::placeholder {
        color: #e5e7eb !important;
        -webkit-text-fill-color: #e5e7eb !important;
        opacity: 1 !important;
    }
    .stDateInput svg { fill: #4b5563 !important; }

    /* ── 달력 팝업 다크 스타일 ── */
    [data-baseweb="calendar"],
    [data-baseweb="popover"] > div {
        background-color: #111111 !important;
        color: #d1d5db !important;
    }
    [data-baseweb="calendar"] * {
        color: #d1d5db !important;
        background-color: transparent !important;
    }
    [data-baseweb="calendar"] [aria-selected="true"] {
        background-color: #34d399 !important;
        color: #000000 !important;
    }
    [data-baseweb="calendar"] td:hover {
        background-color: #333333 !important;
    }
    [data-baseweb="calendar"] th {
        color: #9ca3af !important;
    }

    .stSlider > div > div > div {
        background-color: #4b5563 !important;
    }
    .stSlider [data-testid="stThumbValue"],
    .stSlider [data-testid="stTickBarMin"],
    .stSlider [data-testid="stTickBarMax"] {
        color: #e5e7eb !important;
    }
    .stSlider [role="slider"] {
        background-color: #e5e7eb !important;
        border-color: #e5e7eb !important;
    }
    .stSlider [role="slider"]::before,
    .stSlider div[data-baseweb="slider"] div[role="slider"] {
        background-color: #e5e7eb !important;
    }
    .stSlider div[data-baseweb="slider"] > div:first-child > div {
        background-color: #e5e7eb !important;
    }
    .stSlider div[data-baseweb="slider"] > div > div > div {
        background-color: #e5e7eb !important;
    }

    /* ── 체크박스: 시안 악센트 (모든 셀렉터 강제) ── */
    [role="checkbox"],
    div[role="checkbox"],
    label div[role="checkbox"],
    .stCheckbox div[role="checkbox"],
    [data-testid="stCheckbox"] div[role="checkbox"] {
        background-color: #1a1a2e !important;
        border: 1.5px solid #4b5563 !important;
        border-radius: 4px !important;
        width: 18px !important;
        height: 18px !important;
    }
    [role="checkbox"][aria-checked="true"],
    div[role="checkbox"][aria-checked="true"],
    label div[role="checkbox"][aria-checked="true"],
    .stCheckbox div[role="checkbox"][aria-checked="true"],
    [data-testid="stCheckbox"] div[role="checkbox"][aria-checked="true"] {
        background-color: #0891b2 !important;
        border-color: #0891b2 !important;
        background: #0891b2 !important;
    }
    [role="checkbox"] svg,
    div[role="checkbox"] svg,
    .stCheckbox svg,
    [data-testid="stCheckbox"] svg {
        color: #ffffff !important;
        fill: #ffffff !important;
        stroke: #ffffff !important;
    }
    /* baseweb 체크마크 오버라이드 */
    [data-baseweb="checkbox"] span,
    [data-baseweb="checkbox"] div {
        background-color: transparent !important;
        border-color: #9ca3af !important;
    }
    [data-baseweb="checkbox"] [aria-checked="true"] ~ span,
    [data-baseweb="checkbox"] input:checked + div,
    [data-baseweb="checkbox"] div[aria-checked="true"] {
        background-color: #0891b2 !important;
        border-color: #0891b2 !important;
    }
    /* 체크박스 전체 테두리 강제 */
    [data-baseweb="checkbox"] > div:first-child {
        border-color: #9ca3af !important;
    }
    [data-baseweb="checkbox"] > div:first-child[aria-checked="true"] {
        border-color: #0891b2 !important;
    }

    /* ── 카테고리 행 간격 좁게 + 왼쪽 정렬 ── */
    [data-testid="stHorizontalBlock"] {
        gap: 0.3rem !important;
        align-items: flex-start !important;
    }
    [data-testid="stCaptionContainer"] {
        margin-bottom: -0.3rem !important;
    }
    .stCheckbox {
        text-align: left !important;
    }

    /* ── 라이센스 + 버전 푸터 ── */
    .app-footer {
        text-align: right;
        padding: 4rem 0.5rem 0.5rem 0;
        margin-top: 3rem;
        font-size: 1.1rem;
        color: #d1d5db;
    }

    /* ── Streamlit 요소 보정 ── */
    div[data-testid="stExpander"] {
        background: #111111;
        border: 1px solid #4b5563;
        border-radius: 8px;
    }
    div[data-testid="stExpander"] summary {
        color: #d1d5db !important;
    }
    .stPlotlyChart {
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid #4b5563;
    }
    /* 핀치 줌: 브라우저 기본 터치 동작 차단 → Plotly에 전달 */
    .stPlotlyChart .js-plotly-plot,
    .stPlotlyChart .plotly,
    .stPlotlyChart .plot-container,
    .stPlotlyChart .svg-container,
    .stPlotlyChart .main-svg,
    .stPlotlyChart .draglayer {
        touch-action: none !important;
    }
    hr { border-color: #4b5563; }

    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #000000; }
    ::-webkit-scrollbar-thumb { background: #6b7280; border-radius: 3px; }

    #MainMenu { visibility: hidden; }
    header[data-testid="stHeader"] { background: #000000; }
    footer { visibility: hidden; }
    </style>
    """, unsafe_allow_html=True)


def render_kpi_cards(results: list) -> None:
    """KPI 요약 카드 그리드."""
    if not results:
        return

    cards_html = ""
    for r in results:
        ret_cls = "kpi-positive" if r.cumulative_return > 0 else "kpi-negative"
        cagr_cls = "kpi-positive" if r.cagr > 0 else "kpi-negative"
        color = STRATEGY_COLORS.get(r.strategy_id, "#d1d5db")
        mdd_display = f"-{r.mdd:.1f}" if r.mdd > 0 else f"{r.mdd:.1f}"

        cards_html += (
            f'<div class="kpi-card">'
            f'<div style="position:absolute;top:0;left:0;right:0;height:3px;'
            f'background:{color};border-radius:10px 10px 0 0;"></div>'
            f'<div class="kpi-label">{r.strategy_name}</div>'
            f'<div class="kpi-value {ret_cls}">{r.cumulative_return:+.1f}%</div>'
            f'<div class="kpi-sub">'
            f'CAGR <span class="{cagr_cls}">{r.cagr:+.1f}%</span>'
            f' / MDD <span class="kpi-negative">{mdd_display}%</span>'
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
        color = STRATEGY_COLORS.get(sid, "#d1d5db")
        chips_html += (
            f'<span class="strategy-chip" style="color:{color};border-color:{color};">'
            f'<span class="chip-dot" style="background:{color};"></span>'
            f'{name}</span>'
        )

    st.markdown(f'<div class="chip-container">{chips_html}</div>', unsafe_allow_html=True)


def render_section_header(title: str) -> None:
    """섹션 구분 헤더 (아이콘 없음)."""
    st.markdown(
        f'<div class="section-header">{title}</div>',
        unsafe_allow_html=True,
    )

import streamlit as st

from config.settings import BENCHMARK_NAME, BENCHMARK_TICKER, ETF_LIST
from data.loader import get_trading_days, load_price_data
from engine.backtester import run_backtest, run_multiple_backtests
from engine.trade_analyzer import calculate_trade_stats, extract_trades
from strategies import get_all_strategies, get_strategy
from ui.active_trading import (
    render_normalized_equity_chart,
    render_trade_log,
    render_trade_pnl_chart,
    render_trade_stats_table,
)
from ui.chart import render_cumulative_return_chart, render_donchian_channel_chart
from ui.sidebar import render_sidebar
from ui.styles import (
    inject_custom_css,
    render_header,
    render_kpi_cards,
    render_section_header,
    render_strategy_chips,
)
from ui.summary import render_summary_table

# 활성 매매 전략 ID 목록
ACTIVE_STRATEGY_IDS = {"breakout_trend", "donchian_trend"}

# 페이지 설정
st.set_page_config(
    page_title="ETF 투자 전략 백테스팅",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 다크 테마 CSS 주입
inject_custom_css()

# 사이드바 입력 수집
user_input = render_sidebar()

ticker = user_input["ticker"]
start_date = user_input["start_date"]
end_date = user_input["end_date"]
selected_strategies = user_input["selected_strategies"]
investment_amount = user_input["investment_amount"]

# 전략 파라미터 추출
strategy_params = {
    k: v for k, v in user_input.items()
    if k not in ("ticker", "start_date", "end_date", "selected_strategies", "investment_amount")
}

# 헤더
etf_name = ETF_LIST.get(ticker, ticker)
period_str = f"{start_date.strftime('%Y.%m.%d')} — {end_date.strftime('%Y.%m.%d')}"
render_header(etf_name, period_str)

# 전략 미선택 시 안내
if not selected_strategies:
    st.markdown(
        '<div style="text-align:center;padding:3rem 1rem;color:#8b949e;">'
        '<div style="font-size:2rem;margin-bottom:0.5rem;">📊</div>'
        '<div style="font-size:1rem;font-weight:500;">사이드바에서 투자 전략을 선택하세요</div>'
        '<div style="font-size:0.85rem;margin-top:0.3rem;">전략을 선택하면 백테스트 결과가 표시됩니다</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.stop()

# 선택된 전략 칩 표시
all_strategies = get_all_strategies()
render_strategy_chips(selected_strategies, all_strategies)

# 데이터 로딩
try:
    with st.spinner(f"{etf_name} 데이터 로딩 중..."):
        prices = load_price_data(ticker, start_date, end_date)
        trading_days = get_trading_days(prices)
except ValueError as e:
    st.error(f"데이터 로딩 실패: {e}")
    st.stop()

# 백테스트 실행
with st.spinner("백테스트 실행 중..."):
    results = run_multiple_backtests(
        selected_strategies, prices, investment_amount, trading_days,
        **strategy_params,
    )

# S&P 500 벤치마크
benchmark_result = None
try:
    benchmark_prices = load_price_data(BENCHMARK_TICKER, start_date, end_date)
    benchmark_days = get_trading_days(benchmark_prices)
    benchmark_strategy = get_strategy("dca_monthly")
    benchmark_result = run_backtest(
        benchmark_strategy, benchmark_prices, investment_amount, benchmark_days,
    )
    benchmark_result.strategy_name = BENCHMARK_NAME
    benchmark_result.strategy_id = "benchmark"
except Exception:
    pass

# ── KPI 카드 ──
render_kpi_cards(results)

# ── 누적 수익률 차트 ──
render_section_header("📈", "누적 수익률")
render_cumulative_return_chart(results, benchmark_result)

# ── 요약 지표 테이블 ──
render_section_header("📋", "전략별 요약 지표")
render_summary_table(results)

# ── 활성 매매 전략 분석 ──
active_selected = ACTIVE_STRATEGY_IDS & set(selected_strategies)
if active_selected:
    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)
    render_section_header("🔍", "매매 전략 상세 분석")

    render_normalized_equity_chart(results)

    strategy_stats = []
    for sid in active_selected:
        strategy = get_strategy(sid)
        sigs = strategy.generate_signals(
            prices, investment_amount, trading_days, **strategy_params,
        )
        trades = extract_trades(sigs, prices)
        stats = calculate_trade_stats(trades)
        strategy_stats.append((strategy.name, stats))

        render_trade_pnl_chart(strategy.name, trades)
        render_trade_log(strategy.name, trades)

    render_trade_stats_table(strategy_stats)

# ── 돈치안 채널 차트 ──
donchian_strategies = {"breakout_trend", "donchian_trend"}
if donchian_strategies & set(selected_strategies):
    render_section_header("📊", "돈치안 채널")
    dc_period = strategy_params.get("dc_period", strategy_params.get("breakout_donchian", 18))
    render_donchian_channel_chart(prices, period=dc_period)

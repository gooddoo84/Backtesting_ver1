# Design Ref: §2.1 — 엔트리포인트. 모듈 조합 레이어.
# Plan SC: 설정 변경 시 즉시 백테스트 재실행 및 결과 업데이트

import streamlit as st

from config.settings import BENCHMARK_NAME, BENCHMARK_TICKER, ETF_LIST
from data.loader import get_trading_days, load_price_data
from engine.backtester import run_backtest, run_multiple_backtests
from engine.trade_analyzer import calculate_trade_stats, extract_trades
from strategies import get_strategy
from strategies.base import Strategy
from ui.active_trading import (
    render_normalized_equity_chart,
    render_trade_log,
    render_trade_pnl_chart,
    render_trade_stats_table,
)
from ui.chart import render_cumulative_return_chart, render_donchian_channel_chart
from ui.sidebar import render_sidebar
from ui.summary import render_summary_table

# 활성 매매 전략 ID 목록
ACTIVE_STRATEGY_IDS = {"breakout_trend", "donchian_trend"}

# 페이지 설정
st.set_page_config(
    page_title="ETF 투자 전략 백테스팅",
    page_icon="📊",
    layout="wide",
)

st.title("📊 ETF 투자 전략 백테스팅")
st.markdown("코스피 ETF 대상 다양한 투자 전략의 누적 수익률을 비교합니다.")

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

# 전략 미선택 시 안내
if not selected_strategies:
    st.info("👈 사이드바에서 투자 전략을 하나 이상 선택하세요.")
    st.stop()

# 데이터 로딩
try:
    etf_name = ETF_LIST.get(ticker, ticker)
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

    # 벤치마크는 DCA Monthly로 비교 (동일 투자금)
    benchmark_strategy = get_strategy("dca_monthly")
    benchmark_result = run_backtest(
        benchmark_strategy, benchmark_prices, investment_amount, benchmark_days,
    )
    benchmark_result.strategy_name = BENCHMARK_NAME
    benchmark_result.strategy_id = "benchmark"
except Exception:
    st.warning("S&P 500 벤치마크 데이터를 로딩할 수 없습니다. 벤치마크 없이 표시합니다.")

# 결과 표시
render_cumulative_return_chart(results, benchmark_result)
render_summary_table(results)

# ── 활성 매매 전략 분석 섹션 ──
active_selected = ACTIVE_STRATEGY_IDS & set(selected_strategies)
if active_selected:
    st.divider()
    st.header("🔍 매매 전략 상세 분석")

    # 자산 성장 곡선 (모든 전략 정규화 비교)
    render_normalized_equity_chart(results)

    # 매매 성과 통계 + 개별 매매 차트
    strategy_stats = []
    for sid in active_selected:
        strategy = get_strategy(sid)
        sigs = strategy.generate_signals(
            prices, investment_amount, trading_days, **strategy_params
        )
        trades = extract_trades(sigs, prices)
        stats = calculate_trade_stats(trades)
        strategy_stats.append((strategy.name, stats))

        # 개별 매매 손익 차트
        render_trade_pnl_chart(strategy.name, trades)
        render_trade_log(strategy.name, trades)

    # 통계 비교 테이블
    render_trade_stats_table(strategy_stats)

# 돈치안 채널 그래프 (관련 전략 선택 시)
donchian_strategies = {"breakout_trend", "donchian_trend"}
if donchian_strategies & set(selected_strategies):
    dc_period = strategy_params.get("dc_period", strategy_params.get("breakout_donchian", 18))
    render_donchian_channel_chart(prices, period=dc_period)

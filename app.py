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
from ui.sidebar import render_backtest_settings
from ui.styles import inject_custom_css, render_kpi_cards, render_section_header, render_strategy_chips
from ui.chat_tab import render_chat_tab
from ui.macro_tab import render_macro_tab
from ui.rebalance_tab import render_rebalance_tab
from ui.similarity_tab import render_similarity_tab
from ui.summary import render_summary_table

ACTIVE_STRATEGY_IDS = {"breakout_trend", "donchian_trend"}

st.set_page_config(
    page_title="AI Powered Asset Analysis Board",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_custom_css()

# ── 최상단 타이틀 ──
st.markdown(
    '<div class="board-title">AI Powered Asset Analysis Board</div>',
    unsafe_allow_html=True,
)

# ── 탭 네비게이션 ──
tab_backtest, tab_rebalance, tab_macro, tab_similar, tab_chat = st.tabs(
    ["Back Testing", "포트폴리오 리밸런싱", "국면분석", "유사패턴분석", "분석 Chat Bot"]
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  탭 1: Back Testing
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab_backtest:
    user_input = render_backtest_settings()

    if user_input is None:
        st.info("위에서 투자 전략을 하나 이상 선택하세요.")
    else:
        ticker = user_input["ticker"]
        start_date = user_input["start_date"]
        end_date = user_input["end_date"]
        selected_strategies = user_input["selected_strategies"]
        investment_amount = user_input["investment_amount"]

        strategy_params = {
            k: v for k, v in user_input.items()
            if k not in ("ticker", "start_date", "end_date", "selected_strategies", "investment_amount")
        }

        st.divider()

        all_strategies = get_all_strategies()
        render_strategy_chips(selected_strategies, all_strategies)

        etf_name = ETF_LIST.get(ticker, ticker)
        data_ok = True
        try:
            with st.spinner(f"{etf_name} 데이터 로딩 중..."):
                prices = load_price_data(ticker, start_date, end_date)
                trading_days = get_trading_days(prices)
        except ValueError as e:
            st.error(f"데이터 로딩 실패: {e}")
            data_ok = False

        if data_ok:
            with st.spinner("백테스트 실행 중..."):
                results = run_multiple_backtests(
                    selected_strategies, prices, investment_amount, trading_days,
                    **strategy_params,
                )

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

            render_kpi_cards(results)

            render_section_header("누적 수익률")
            render_cumulative_return_chart(results, benchmark_result)

            render_section_header("전략별 요약 지표")
            render_summary_table(results)

            active_selected = ACTIVE_STRATEGY_IDS & set(selected_strategies)
            if active_selected:
                st.divider()
                render_section_header("매매 전략 상세 분석")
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

            donchian_strategies = {"breakout_trend", "donchian_trend"}
            if donchian_strategies & set(selected_strategies):
                render_section_header("돈치안 채널")
                dc_period = strategy_params.get("dc_period", strategy_params.get("breakout_donchian", 18))
                render_donchian_channel_chart(prices, period=dc_period)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  탭 2: 포트폴리오 리밸런싱
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab_rebalance:
    render_rebalance_tab()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  탭 3: 국면분석
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab_macro:
    render_macro_tab()

with tab_similar:
    render_similarity_tab()

with tab_chat:
    render_chat_tab()

# ── 푸터 ──
st.markdown(
    '<div class="app-footer">&copy; powered by gooddoo-ai &nbsp; v1.0.0</div>',
    unsafe_allow_html=True,
)

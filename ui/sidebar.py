from __future__ import annotations

# Design Ref: §4.7 — 사이드바 UI (ETF 선택, 기간, 전략, 투자금)
# Plan SC: ETF 선택/기간 변경/전략 변경 시 즉시 결과 갱신

from datetime import date, timedelta

import streamlit as st

from config.settings import (
    DEFAULT_BREAKOUT_ATR,
    DEFAULT_BREAKOUT_DONCHIAN,
    DEFAULT_BREAKOUT_VOL_MULT,
    DEFAULT_DC_MA_FAST,
    DEFAULT_DC_MA_SLOW,
    DEFAULT_DC_PERIOD,
    DEFAULT_DC_RR_RATIO,
    DEFAULT_DIP_THRESHOLD,
    DEFAULT_INVESTMENT,
    DEFAULT_MA_LONG,
    DEFAULT_MA_SHORT,
    DEFAULT_YEARS,
    ETF_LIST,
    STRATEGY_DESCRIPTIONS,
)
from strategies import get_all_strategies
from strategies.base import Strategy


def render_sidebar() -> dict:
    """
    사이드바 UI를 렌더링하고 사용자 입력을 반환한다.

    Returns:
        사용자 설정 딕셔너리
    """
    strategies = get_all_strategies()

    st.sidebar.header("설정")

    # ETF 선택
    etf_options = list(ETF_LIST.keys())
    etf_labels = [f"{ETF_LIST[t]} ({t})" for t in etf_options]
    selected_idx = st.sidebar.selectbox(
        "ETF 선택",
        range(len(etf_options)),
        format_func=lambda i: etf_labels[i],
    )
    ticker = etf_options[selected_idx]

    # 기간 설정
    st.sidebar.subheader("투자 기간")
    today = date.today()
    default_start = today - timedelta(days=DEFAULT_YEARS * 365)
    start_date = st.sidebar.date_input("시작일", value=default_start)
    end_date = st.sidebar.date_input("종료일", value=today)

    # 전략 선택 (다중)
    st.sidebar.subheader("투자 전략")
    strategy_options = {sid: s.name for sid, s in strategies.items()}
    selected_strategies = st.sidebar.multiselect(
        "전략 선택 (복수 가능)",
        options=list(strategy_options.keys()),
        default=["dca_weekly", "dca_monthly"],
        format_func=lambda sid: strategy_options[sid],
    )

    # 선택된 전략 설명 표시
    if selected_strategies:
        with st.sidebar.expander("💡 전략 설명", expanded=True):
            for sid in selected_strategies:
                desc = STRATEGY_DESCRIPTIONS.get(sid, "")
                st.markdown(f"**{strategy_options[sid]}**\n\n{desc}")

    # 투자금 입력
    st.sidebar.subheader("투자금")
    investment_amount = st.sidebar.number_input(
        "회당 투자금 (원)",
        min_value=10_000,
        max_value=100_000_000,
        value=DEFAULT_INVESTMENT,
        step=10_000,
    )

    # 전략별 파라미터
    params: dict = {}
    if "dip_buying" in selected_strategies:
        st.sidebar.subheader("Dip Buying 설정")
        dip_pct = st.sidebar.slider(
            "하락 임계값 (%)",
            min_value=-20,
            max_value=-1,
            value=int(DEFAULT_DIP_THRESHOLD * 100),
        )
        params["dip_threshold"] = dip_pct / 100

    if "momentum" in selected_strategies:
        st.sidebar.subheader("Momentum 설정")
        params["ma_short"] = st.sidebar.number_input(
            "단기 이동평균 (일)", min_value=5, max_value=100, value=DEFAULT_MA_SHORT
        )
        params["ma_long"] = st.sidebar.number_input(
            "장기 이동평균 (일)", min_value=50, max_value=500, value=DEFAULT_MA_LONG
        )

    if "breakout_trend" in selected_strategies:
        st.sidebar.subheader("돌파 추세추종 설정")
        params["breakout_donchian"] = st.sidebar.number_input(
            "Donchian 채널 (일)", min_value=5, max_value=50, value=DEFAULT_BREAKOUT_DONCHIAN
        )
        params["breakout_atr"] = st.sidebar.number_input(
            "ATR 기간 (일)", min_value=5, max_value=30, value=DEFAULT_BREAKOUT_ATR
        )
        vol_mult_pct = st.sidebar.slider(
            "거래량 배수 (x)", min_value=1.0, max_value=3.0,
            value=DEFAULT_BREAKOUT_VOL_MULT, step=0.1,
        )
        params["breakout_vol_mult"] = vol_mult_pct

    if "donchian_trend" in selected_strategies:
        st.sidebar.subheader("돈치안 추세추종 설정")
        params["dc_period"] = st.sidebar.number_input(
            "Donchian 채널 (일)", min_value=5, max_value=50, value=DEFAULT_DC_PERIOD,
            key="dc_period",
        )
        params["dc_ma_fast"] = st.sidebar.number_input(
            "단기 이평 (일)", min_value=3, max_value=20, value=DEFAULT_DC_MA_FAST,
        )
        params["dc_ma_slow"] = st.sidebar.number_input(
            "장기 이평 (일)", min_value=10, max_value=100, value=DEFAULT_DC_MA_SLOW,
            key="dc_ma_slow",
        )
        params["dc_rr_ratio"] = st.sidebar.slider(
            "손익비 (R:R)", min_value=1.0, max_value=5.0,
            value=DEFAULT_DC_RR_RATIO, step=0.5,
        )

    return {
        "ticker": ticker,
        "start_date": start_date,
        "end_date": end_date,
        "selected_strategies": selected_strategies,
        "investment_amount": investment_amount,
        **params,
    }

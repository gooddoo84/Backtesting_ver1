from __future__ import annotations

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
    STRATEGY_CATEGORIES,
    STRATEGY_META,
)
from strategies import get_all_strategies


def render_backtest_settings() -> dict | None:
    """백테스트 설정을 인라인으로 렌더링. 전략 미선택 시 None 반환."""
    strategies = get_all_strategies()

    # ── Row 1: ETF / 기간 / 투자금 ──
    c_etf, c_start, c_end, c_amount = st.columns([2, 1.5, 1.5, 1.5])

    with c_etf:
        etf_options = list(ETF_LIST.keys())
        etf_labels = [f"{ETF_LIST[t]} ({t})" for t in etf_options]
        selected_idx = st.selectbox(
            "ETF 선택",
            range(len(etf_options)),
            format_func=lambda i: etf_labels[i],
        )
        ticker = etf_options[selected_idx]

    today = date.today()
    default_start = today - timedelta(days=DEFAULT_YEARS * 365)
    with c_start:
        start_date = st.date_input("시작일", value=default_start)
    with c_end:
        end_date = st.date_input("종료일", value=today)
    with c_amount:
        investment_amount = st.number_input(
            "회당 투자금 (원)",
            min_value=10_000,
            max_value=100_000_000,
            value=DEFAULT_INVESTMENT,
            step=10_000,
        )

    # ── Row 2: 전략 선택 (카테고리별 가로 체크박스) ──
    st.markdown("**전략 선택**")

    cat_groups: dict[str, list[str]] = {}
    for sid in strategies:
        meta = STRATEGY_META.get(sid, {})
        cat = meta.get("category", "기타")
        cat_groups.setdefault(cat, []).append(sid)

    defaults = {"dca_weekly", "dca_monthly"}
    selected: list[str] = []

    for cat_name, _cat_desc in STRATEGY_CATEGORIES:
        sids = cat_groups.get(cat_name, [])
        if not sids:
            continue

        cols = st.columns([0.8] + [1] * len(sids))
        with cols[0]:
            st.caption(cat_name)

        for i, sid in enumerate(sids):
            s = strategies[sid]
            with cols[i + 1]:
                checked = st.checkbox(
                    s.name,
                    value=sid in defaults,
                    key=f"strat_{sid}",
                )
                if checked:
                    selected.append(sid)

    if not selected:
        return None

    # ── Row 3: 전략별 파라미터 (해당 전략 선택 시만 표시) ──
    params: dict = {}
    param_strategies = [s for s in ("dip_buying", "momentum", "breakout_trend", "donchian_trend") if s in selected]

    if param_strategies:
        with st.expander("전략 파라미터 설정", expanded=False):
            if "dip_buying" in selected:
                st.markdown("**Dip Buying**")
                dip_pct = st.slider(
                    "하락 임계값 (%)", min_value=-20, max_value=-1,
                    value=int(DEFAULT_DIP_THRESHOLD * 100),
                )
                params["dip_threshold"] = dip_pct / 100

            if "momentum" in selected:
                st.markdown("**Momentum**")
                mc1, mc2 = st.columns(2)
                with mc1:
                    params["ma_short"] = st.number_input(
                        "단기 이동평균 (일)", min_value=5, max_value=100, value=DEFAULT_MA_SHORT,
                    )
                with mc2:
                    params["ma_long"] = st.number_input(
                        "장기 이동평균 (일)", min_value=50, max_value=500, value=DEFAULT_MA_LONG,
                    )

            if "breakout_trend" in selected:
                st.markdown("**돌파 추세추종**")
                bc1, bc2, bc3 = st.columns(3)
                with bc1:
                    params["breakout_donchian"] = st.number_input(
                        "Donchian 채널 (일)", min_value=5, max_value=50, value=DEFAULT_BREAKOUT_DONCHIAN,
                    )
                with bc2:
                    params["breakout_atr"] = st.number_input(
                        "ATR 기간 (일)", min_value=5, max_value=30, value=DEFAULT_BREAKOUT_ATR,
                    )
                with bc3:
                    params["breakout_vol_mult"] = st.slider(
                        "거래량 배수 (x)", min_value=1.0, max_value=3.0,
                        value=DEFAULT_BREAKOUT_VOL_MULT, step=0.1,
                    )

            if "donchian_trend" in selected:
                st.markdown("**돈치안 추세추종**")
                dc1, dc2, dc3, dc4 = st.columns(4)
                with dc1:
                    params["dc_period"] = st.number_input(
                        "Donchian 채널 (일)", min_value=5, max_value=50, value=DEFAULT_DC_PERIOD,
                        key="dc_period",
                    )
                with dc2:
                    params["dc_ma_fast"] = st.number_input(
                        "단기 이평 (일)", min_value=3, max_value=20, value=DEFAULT_DC_MA_FAST,
                    )
                with dc3:
                    params["dc_ma_slow"] = st.number_input(
                        "장기 이평 (일)", min_value=10, max_value=100, value=DEFAULT_DC_MA_SLOW,
                        key="dc_ma_slow",
                    )
                with dc4:
                    params["dc_rr_ratio"] = st.slider(
                        "손익비 (R:R)", min_value=1.0, max_value=5.0,
                        value=DEFAULT_DC_RR_RATIO, step=0.5,
                    )

    return {
        "ticker": ticker,
        "start_date": start_date,
        "end_date": end_date,
        "selected_strategies": selected,
        "investment_amount": investment_amount,
        **params,
    }

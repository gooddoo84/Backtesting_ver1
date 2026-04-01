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
from ui.styles import RISK_COLORS, STRATEGY_COLORS


def _render_strategy_selector(strategies: dict) -> list[str]:
    """카테고리별로 그룹화된 체크박스 전략 선택기."""
    # 카테고리별 전략 그룹
    cat_groups: dict[str, list[str]] = {}
    for sid in strategies:
        meta = STRATEGY_META.get(sid, {})
        cat = meta.get("category", "기타")
        cat_groups.setdefault(cat, []).append(sid)

    # 기본 선택값 (최초 한 번만)
    defaults = {"dca_weekly", "dca_monthly"}

    selected: list[str] = []

    for cat_name, _cat_desc in STRATEGY_CATEGORIES:
        sids = cat_groups.get(cat_name, [])
        if not sids:
            continue

        st.caption(cat_name)

        for sid in sids:
            s = strategies[sid]
            meta = STRATEGY_META.get(sid, {})
            icon = meta.get("icon", "📌")
            short_desc = meta.get("short", "")
            risk = meta.get("risk", "")

            label = f"{icon} {s.name}  ·  {short_desc}"
            checked = st.checkbox(
                label,
                value=sid in defaults,
                key=f"strat_{sid}",
            )
            if checked:
                selected.append(sid)

    return selected


def render_sidebar() -> dict:
    """사이드바 UI를 렌더링하고 사용자 입력을 반환한다."""
    strategies = get_all_strategies()

    with st.sidebar:
        st.markdown("### 설정")

        # ── ETF 선택 ──
        st.markdown("**🏦 ETF 선택**")
        etf_options = list(ETF_LIST.keys())
        etf_labels = [f"{ETF_LIST[t]} ({t})" for t in etf_options]
        selected_idx = st.selectbox(
            "ETF",
            range(len(etf_options)),
            format_func=lambda i: etf_labels[i],
            label_visibility="collapsed",
        )
        ticker = etf_options[selected_idx]

        st.divider()

        # ── 기간 설정 ──
        st.markdown("**📆 투자 기간**")
        today = date.today()
        default_start = today - timedelta(days=DEFAULT_YEARS * 365)
        col_s, col_e = st.columns(2)
        with col_s:
            start_date = st.date_input("시작", value=default_start)
        with col_e:
            end_date = st.date_input("종료", value=today)

        st.divider()

        # ── 투자금 ──
        st.markdown("**💵 투자금**")
        investment_amount = st.number_input(
            "회당 투자금 (원)",
            min_value=10_000,
            max_value=100_000_000,
            value=DEFAULT_INVESTMENT,
            step=10_000,
            label_visibility="collapsed",
        )
        st.caption(f"회당 {investment_amount:,.0f}원")

        st.divider()

        # ── 전략 선택 ──
        st.markdown("**📊 전략 선택**")
        selected_strategies = _render_strategy_selector(strategies)

        # ── 전략 파라미터 ──
        params: dict = {}

        if "dip_buying" in selected_strategies:
            st.divider()
            st.markdown("**📉 Dip Buying 설정**")
            dip_pct = st.slider(
                "하락 임계값 (%)",
                min_value=-20,
                max_value=-1,
                value=int(DEFAULT_DIP_THRESHOLD * 100),
            )
            params["dip_threshold"] = dip_pct / 100

        if "momentum" in selected_strategies:
            st.divider()
            st.markdown("**🚀 Momentum 설정**")
            params["ma_short"] = st.number_input(
                "단기 이동평균 (일)", min_value=5, max_value=100, value=DEFAULT_MA_SHORT,
            )
            params["ma_long"] = st.number_input(
                "장기 이동평균 (일)", min_value=50, max_value=500, value=DEFAULT_MA_LONG,
            )

        if "breakout_trend" in selected_strategies:
            st.divider()
            st.markdown("**⚡ 돌파 추세추종 설정**")
            params["breakout_donchian"] = st.number_input(
                "Donchian 채널 (일)", min_value=5, max_value=50, value=DEFAULT_BREAKOUT_DONCHIAN,
            )
            params["breakout_atr"] = st.number_input(
                "ATR 기간 (일)", min_value=5, max_value=30, value=DEFAULT_BREAKOUT_ATR,
            )
            params["breakout_vol_mult"] = st.slider(
                "거래량 배수 (x)", min_value=1.0, max_value=3.0,
                value=DEFAULT_BREAKOUT_VOL_MULT, step=0.1,
            )

        if "donchian_trend" in selected_strategies:
            st.divider()
            st.markdown("**🔥 돈치안 추세추종 설정**")
            params["dc_period"] = st.number_input(
                "Donchian 채널 (일)", min_value=5, max_value=50, value=DEFAULT_DC_PERIOD,
                key="dc_period",
            )
            params["dc_ma_fast"] = st.number_input(
                "단기 이평 (일)", min_value=3, max_value=20, value=DEFAULT_DC_MA_FAST,
            )
            params["dc_ma_slow"] = st.number_input(
                "장기 이평 (일)", min_value=10, max_value=100, value=DEFAULT_DC_MA_SLOW,
                key="dc_ma_slow",
            )
            params["dc_rr_ratio"] = st.slider(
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

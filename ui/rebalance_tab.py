from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from rebalance.config import (
    DEFAULT_FEE_KR_BUY, DEFAULT_FEE_KR_SELL,
    DEFAULT_FEE_US_BUY, DEFAULT_FEE_US_SELL,
    DEFAULT_FX_SPREAD, DEFAULT_INITIAL_KRW,
    DEFAULT_REBAL_THRESHOLD, PRESET_COMBOS, PRESET_MAP,
)
from rebalance.engine import FeeSettings, RebalanceResult, build_daily_dataframe, run_rebalance_backtest
from ui.styles import PLOTLY_LAYOUT, LEGEND_STYLE, TOUCH_CONFIG, render_section_header
from utils.formatting import format_krw, format_percent


def render_rebalance_tab() -> None:
    """포트폴리오 리밸런싱 백테스트 탭."""

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    #  설정 폼 (버튼 클릭 시 실행)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    with st.form(key="rebalance_form"):
        # ── 1행: 프리셋 + 기간 ──
        col_preset, col_dates = st.columns([3, 3])

        with col_preset:
            st.markdown("**프리셋 선택**")
            preset_names = [p.name for p in PRESET_COMBOS]
            selected_name = st.selectbox(
                "주식+채권 조합",
                preset_names,
                index=0,
                key="rb_preset",
            )
            st.caption(f"초기 투자금: {format_krw(DEFAULT_INITIAL_KRW)} / 시작 비중: 50:50")

        with col_dates:
            st.markdown("**백테스트 기간**")
            c1, c2 = st.columns(2)
            today = date.today()
            default_start = today - timedelta(days=365 * 5)
            start_date = c1.date_input("시작일", value=default_start, max_value=today, key="rb_start")
            end_date = c2.date_input("종료일", value=today, max_value=today, key="rb_end")

        # ── 2행: 리밸런싱 비율 슬라이더 ──
        st.markdown("---")
        st.markdown("**리밸런싱 트리거 비율**")
        rebal_ratio = st.slider(
            "어느 한 자산의 비중(%)이 이 값을 초과하면 50:50으로 리밸런싱합니다",
            min_value=55,
            max_value=90,
            value=70,
            step=1,
            key="rb_ratio",
        )
        st.caption(
            f"예: 주식 비중이 {rebal_ratio}% 초과 또는 {100 - rebal_ratio}% 미만 → 리밸런싱 "
            f"({rebal_ratio}:{100 - rebal_ratio} 또는 {100 - rebal_ratio}:{rebal_ratio} 초과 시)"
        )

        # ── 3행: 수수료 ──
        with st.expander("수수료 상세 설정"):
            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                fee_kr_buy = st.number_input(
                    "국내 ETF 매수 수수료 (%)", value=DEFAULT_FEE_KR_BUY * 100,
                    min_value=0.0, max_value=1.0, step=0.001, format="%.3f", key="rb_fkb",
                ) / 100
                fee_kr_sell = st.number_input(
                    "국내 ETF 매도 수수료 (%)", value=DEFAULT_FEE_KR_SELL * 100,
                    min_value=0.0, max_value=1.0, step=0.001, format="%.3f", key="rb_fks",
                ) / 100
            with fc2:
                fee_us_buy = st.number_input(
                    "미국 ETF 매수 수수료 (%)", value=DEFAULT_FEE_US_BUY * 100,
                    min_value=0.0, max_value=1.0, step=0.001, format="%.3f", key="rb_fub",
                ) / 100
                fee_us_sell = st.number_input(
                    "미국 ETF 매도 수수료 (%)", value=DEFAULT_FEE_US_SELL * 100,
                    min_value=0.0, max_value=1.0, step=0.001, format="%.3f", key="rb_fus",
                ) / 100
            with fc3:
                fx_spread = st.number_input(
                    "환전 스프레드 (%)", value=DEFAULT_FX_SPREAD * 100,
                    min_value=0.0, max_value=2.0, step=0.01, format="%.2f", key="rb_fxs",
                ) / 100

        # ── 실행 버튼 ──
        submitted = st.form_submit_button(
            "백테스트 실행",
            use_container_width=True,
            type="primary",
        )

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    #  결과 (버튼 클릭 후)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    if not submitted:
        st.info("설정을 선택한 뒤 **백테스트 실행** 버튼을 눌러주세요.")
        return

    preset = PRESET_MAP[selected_name]
    threshold = (rebal_ratio - 50) / 100.0
    fees = FeeSettings(
        kr_buy=fee_kr_buy, kr_sell=fee_kr_sell,
        us_buy=fee_us_buy, us_sell=fee_us_sell,
        fx_spread=fx_spread,
    )

    if start_date >= end_date:
        st.warning("시작일이 종료일보다 이전이어야 합니다.")
        return

    try:
        with st.spinner("리밸런싱 백테스트 실행 중..."):
            result = run_rebalance_backtest(
                preset=preset,
                start_date=start_date,
                end_date=end_date,
                threshold=threshold,
                fees=fees,
            )
    except ValueError as e:
        st.error(f"백테스트 실패: {e}")
        return

    if not result.snapshots:
        st.warning("결과 데이터가 없습니다.")
        return

    st.divider()

    # ── 결과 요약 KPI ──
    _render_summary_kpi(result)

    # ── 차트 ──
    is_us = result.market == "US"

    render_section_header("총 자산 가치 변화 (KRW)")
    _render_value_chart(result, currency="KRW")

    if is_us:
        render_section_header("총 자산 가치 변화 (USD)")
        _render_value_chart(result, currency="USD")

    render_section_header("누적 수익률 (%)")
    _render_return_chart(result)

    # ── 리밸런싱 로그 ──
    if result.rebalance_logs:
        render_section_header(f"리밸런싱 기록 ({result.rebalance_count}회)")
        _render_rebalance_log_table(result)

    # ── 비중 변동 로그 ──
    if result.weight_logs:
        render_section_header("비중 변동 로그")
        _render_weight_log_table(result)

    # ── 상세 데이터 테이블 + CSV 다운로드 ──
    render_section_header("일별 상세 데이터")
    df = build_daily_dataframe(result)

    with st.expander("데이터 테이블 보기"):
        st.dataframe(df, use_container_width=True, height=400)

    csv = df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "CSV 다운로드",
        data=csv,
        file_name=f"rebalance_{preset.stock_ticker}_{preset.bond_ticker}.csv",
        mime="text/csv",
    )


# ── 내부 렌더링 함수 ──


def _render_summary_kpi(result: RebalanceResult) -> None:
    """결과 요약 KPI 카드."""
    is_us = result.market == "US"

    ret_cls = "kpi-positive" if result.total_return_pct > 0 else "kpi-negative"
    cagr_cls = "kpi-positive" if result.cagr_pct > 0 else "kpi-negative"

    cards = [
        ("최종 평가금액", format_krw(result.final_value_krw), ret_cls),
        ("총 수익률", f"{result.total_return_pct:+.2f}%", ret_cls),
        ("CAGR", f"{result.cagr_pct:+.2f}%", cagr_cls),
        ("MDD", f"-{result.mdd_pct:.2f}%", "kpi-negative"),
        ("리밸런싱 횟수", f"{result.rebalance_count}회", "kpi-neutral"),
        ("총 수수료", format_krw(result.total_fee_krw), "kpi-neutral"),
    ]

    if is_us:
        cards.append(("총 환전비용", format_krw(result.total_fx_cost_krw), "kpi-neutral"))
        fx_cls = "kpi-positive" if result.fx_effect_krw > 0 else "kpi-negative"
        cards.append(("환율 효과", format_krw(result.fx_effect_krw), fx_cls))

    if is_us:
        usd_ret_cls = "kpi-positive" if result.total_return_usd_pct > 0 else "kpi-negative"
        usd_cagr_cls = "kpi-positive" if result.cagr_usd_pct > 0 else "kpi-negative"
        cards.append(("USD 수익률", f"{result.total_return_usd_pct:+.2f}%", usd_ret_cls))
        cards.append(("USD CAGR", f"{result.cagr_usd_pct:+.2f}%", usd_cagr_cls))

    html = ""
    for label, value, cls in cards:
        html += (
            f'<div class="kpi-card">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value {cls}">{value}</div>'
            f'</div>'
        )

    st.markdown(f'<div class="kpi-grid">{html}</div>', unsafe_allow_html=True)


def _render_value_chart(result: RebalanceResult, currency: str = "KRW") -> None:
    """총 자산 가치 시계열 차트 (리밸런싱 마커 포함)."""
    dates = [s.date for s in result.snapshots]

    if currency == "USD":
        values = [s.total_value_usd for s in result.snapshots]
        y_title = "총 자산 (USD)"
        fmt = "$,.0f"
    else:
        values = [s.total_value_krw for s in result.snapshots]
        y_title = "총 자산 (KRW)"
        fmt = ",.0f"

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=values,
        mode="lines",
        name="총 자산",
        line=dict(color="#34d399", width=2),
        hovertemplate="%{x}<br>%{y:" + fmt + "}<extra></extra>",
    ))

    # 리밸런싱 마커
    rebal_dates = [s.date for s in result.snapshots if s.rebalanced]
    rebal_values = [
        s.total_value_usd if currency == "USD" else s.total_value_krw
        for s in result.snapshots if s.rebalanced
    ]
    if rebal_dates:
        fig.add_trace(go.Scatter(
            x=rebal_dates, y=rebal_values,
            mode="markers",
            name="리밸런싱",
            marker=dict(color="#fbbf24", size=8, symbol="diamond"),
            hovertemplate="%{x}<br>리밸런싱<extra></extra>",
        ))

    fig.update_layout(
        **PLOTLY_LAYOUT,
        height=400,
        legend=LEGEND_STYLE,
        yaxis_title=y_title,
        margin=dict(l=60, r=20, t=30, b=40),
    )
    st.plotly_chart(fig, use_container_width=True, config=TOUCH_CONFIG)


def _render_return_chart(result: RebalanceResult) -> None:
    """누적 수익률 차트 (KRW + USD)."""
    dates = [s.date for s in result.snapshots]
    krw_returns = [s.cumul_return_pct for s in result.snapshots]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=krw_returns,
        mode="lines",
        name="수익률 (KRW)",
        line=dict(color="#34d399", width=2),
        hovertemplate="%{x}<br>%{y:+.2f}%<extra></extra>",
    ))

    if result.market == "US":
        usd_returns = [s.cumul_return_usd_pct for s in result.snapshots]
        fig.add_trace(go.Scatter(
            x=dates, y=usd_returns,
            mode="lines",
            name="수익률 (USD)",
            line=dict(color="#38bdf8", width=2),
            hovertemplate="%{x}<br>%{y:+.2f}%<extra></extra>",
        ))

    # 0% 기준선
    fig.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.2)")

    # 리밸런싱 마커
    rebal_dates = [s.date for s in result.snapshots if s.rebalanced]
    rebal_rets = [s.cumul_return_pct for s in result.snapshots if s.rebalanced]
    if rebal_dates:
        fig.add_trace(go.Scatter(
            x=rebal_dates, y=rebal_rets,
            mode="markers",
            name="리밸런싱",
            marker=dict(color="#fbbf24", size=8, symbol="diamond"),
            hovertemplate="%{x}<br>리밸런싱<extra></extra>",
        ))

    fig.update_layout(
        **PLOTLY_LAYOUT,
        height=400,
        legend=LEGEND_STYLE,
        yaxis_title="누적 수익률 (%)",
        margin=dict(l=60, r=20, t=30, b=40),
    )
    st.plotly_chart(fig, use_container_width=True, config=TOUCH_CONFIG)


def _render_rebalance_log_table(result: RebalanceResult) -> None:
    """리밸런싱 로그 테이블."""
    rows = []
    for log in result.rebalance_logs:
        rows.append({
            "날짜": log.date,
            "직전 비중 (주식:채권)": f"{log.weight_before[0]:.1f}:{log.weight_before[1]:.1f}",
            "직후 비중 (주식:채권)": f"{log.weight_after[0]:.1f}:{log.weight_after[1]:.1f}",
            "매도 자산": log.sell_asset,
            "매도 수량": f"{log.sell_shares:.4f}",
            "매도 금액": f"{log.sell_amount:,.2f}",
            "매수 자산": log.buy_asset,
            "매수 수량": f"{log.buy_shares:.4f}",
            "매수 금액": f"{log.buy_amount:,.2f}",
            "수수료": f"{log.fee:,.4f}",
            "환전": log.fx_note,
        })
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)


def _render_weight_log_table(result: RebalanceResult) -> None:
    """비중 변동 로그 테이블."""
    rows = []
    for log in result.weight_logs:
        rows.append({
            "날짜": log.date,
            "주식 평가": f"{log.stock_value:,.2f}",
            "채권 평가": f"{log.bond_value:,.2f}",
            "총 평가": f"{log.total_value:,.2f}",
            "비중 (주식:채권)": f"{log.stock_weight_pct}:{log.bond_weight_pct}",
            "환율": f"{log.fx_rate:,.2f}",
            "주식 수량": f"{log.stock_shares:.4f}",
            "채권 수량": f"{log.bond_shares:.4f}",
            "현금": f"{log.cash:,.2f}",
            "누적 수수료": f"{log.cumul_fee:,.4f}",
            "누적 환전비용": f"{log.cumul_fx_cost:,.0f}",
        })
    df = pd.DataFrame(rows)

    with st.expander(f"비중 변동 로그 ({len(rows)}건)"):
        st.dataframe(df, use_container_width=True, hide_index=True, height=300)

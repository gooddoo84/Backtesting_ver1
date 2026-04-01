from __future__ import annotations

# 활성 매매 전략 전용 분석 UI
# 1) 자산 성장 곡선 (동일 원금 기준 정규화)
# 2) 매매 성과 통계 테이블
# 3) 개별 매매 손익 차트
# 4) 매매 기록 테이블

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from engine.portfolio import BacktestResult
from engine.trade_analyzer import TradeRecord, TradeStats
from utils.formatting import format_krw, format_number, format_percent


def render_normalized_equity_chart(results: list[BacktestResult]) -> None:
    """
    자산 성장 곡선: 모든 전략을 100만원 시작 기준으로 정규화하여 비교.
    적립식과 매매 전략을 공정하게 비교 가능.
    """
    fig = go.Figure()

    for result in results:
        if not result.snapshots or result.total_invested == 0:
            continue

        dates = [s.date for s in result.snapshots]
        # 정규화: (현재 평가 / 총 투입금) × 기준금
        base = 1_000_000  # 100만원 기준
        values = [
            s.current_value / result.total_invested * base
            if result.total_invested > 0 else base
            for s in result.snapshots
        ]

        fig.add_trace(go.Scatter(
            x=dates,
            y=values,
            mode="lines",
            name=result.strategy_name,
            hovertemplate="%{x}<br>%{fullData.name}: %{y:,.0f}원<extra></extra>",
        ))

    # 기준선 (100만원)
    if results and results[0].snapshots:
        dates = [results[0].snapshots[0].date, results[0].snapshots[-1].date]
        fig.add_trace(go.Scatter(
            x=dates, y=[1_000_000, 1_000_000],
            mode="lines", name="기준 (100만원)",
            line=dict(dash="dot", color="gray", width=1),
        ))

    fig.update_layout(
        title="💰 자산 성장 곡선 (100만원 기준 정규화)",
        xaxis_title="날짜",
        yaxis_title="평가 금액 (원)",
        yaxis_tickformat=",",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=450,
    )

    st.plotly_chart(fig, use_container_width=True)


def render_trade_stats_table(
    strategy_stats: list[tuple[str, TradeStats]],
) -> None:
    """활성 매매 전략별 성과 통계 비교 테이블."""
    if not strategy_stats:
        return

    st.subheader("📊 매매 전략 성과 분석")

    rows = []
    for name, stats in strategy_stats:
        rows.append({
            "전략": name,
            "총 매매": f"{stats.total_trades}회",
            "롱/숏": f"{stats.long_trades}/{stats.short_trades}",
            "승률": format_percent(stats.win_rate),
            "평균 수익": format_krw(stats.avg_win),
            "평균 손실": format_krw(stats.avg_loss),
            "평균 수익률": format_percent(stats.avg_win_pct),
            "평균 손실률": format_percent(stats.avg_loss_pct),
            "Profit Factor": format_number(stats.profit_factor, 2),
            "최대 수익": format_krw(stats.largest_win),
            "최대 손실": format_krw(stats.largest_loss),
            "평균 보유": f"{stats.avg_holding_days:.1f}일",
            "기대값/매매": format_krw(stats.expectancy),
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_trade_pnl_chart(
    strategy_name: str,
    trades: list[TradeRecord],
) -> None:
    """개별 매매 손익 바 차트."""
    if not trades:
        return

    dates = [f"{t.entry_date}" for t in trades]
    pnls = [t.pnl for t in trades]
    colors = ["#4CAF50" if p > 0 else "#F44336" for p in pnls]
    directions = [t.direction for t in trades]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=list(range(len(trades))),
        y=pnls,
        marker_color=colors,
        text=[f"{d} {format_krw(p)}" for d, p in zip(directions, pnls)],
        hovertemplate=(
            "매매 #%{x}<br>"
            "진입: %{customdata[0]}<br>"
            "청산: %{customdata[1]}<br>"
            "방향: %{customdata[2]}<br>"
            "손익: %{y:,.0f}원<br>"
            "수익률: %{customdata[3]:.2f}%"
            "<extra></extra>"
        ),
        customdata=[(t.entry_date, t.exit_date, t.direction, t.return_pct) for t in trades],
    ))

    fig.update_layout(
        title=f"📈 {strategy_name} — 매매별 손익",
        xaxis_title="매매 #",
        yaxis_title="손익 (원)",
        yaxis_tickformat=",",
        height=350,
        showlegend=False,
    )

    # 0선
    fig.add_hline(y=0, line_dash="dash", line_color="gray", line_width=1)

    st.plotly_chart(fig, use_container_width=True)


def render_trade_log(
    strategy_name: str,
    trades: list[TradeRecord],
) -> None:
    """개별 매매 기록 테이블 (접을 수 있는 expander)."""
    if not trades:
        return

    with st.expander(f"📋 {strategy_name} — 매매 기록 ({len(trades)}건)", expanded=False):
        rows = []
        for i, t in enumerate(trades, 1):
            rows.append({
                "#": i,
                "방향": t.direction,
                "진입일": t.entry_date,
                "청산일": t.exit_date,
                "진입가": format_krw(t.entry_price),
                "청산가": format_krw(t.exit_price),
                "투자금": format_krw(t.investment),
                "손익": format_krw(t.pnl),
                "수익률": format_percent(t.return_pct),
                "보유일": f"{t.holding_days}일",
            })
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

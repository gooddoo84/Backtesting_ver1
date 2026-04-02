from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from engine.portfolio import BacktestResult
from engine.trade_analyzer import TradeRecord, TradeStats
from ui.styles import LEGEND_STYLE, PLOTLY_LAYOUT, STRATEGY_COLORS, TOUCH_CONFIG
from utils.formatting import format_krw, format_number, format_percent

# 축 제목 흰색 스타일
_AXIS_TITLE_FONT = dict(color="#d1d5db", size=12)


def render_normalized_equity_chart(results: list[BacktestResult]) -> None:
    """자산 성장 곡선: 100만원 기준 정규화 비교."""
    fig = go.Figure()

    for result in results:
        if not result.snapshots or result.total_invested == 0:
            continue

        dates = [s.date for s in result.snapshots]
        base = 1_000_000
        values = [
            s.current_value / result.total_invested * base
            if result.total_invested > 0 else base
            for s in result.snapshots
        ]
        color = STRATEGY_COLORS.get(result.strategy_id, "#ffffff")

        fig.add_trace(go.Scatter(
            x=dates, y=values,
            mode="lines",
            name=result.strategy_name,
            line=dict(color=color, width=2),
            hovertemplate="%{x}<br>%{fullData.name}: %{y:,.0f}원<extra></extra>",
        ))

    if results and results[0].snapshots:
        dates = [results[0].snapshots[0].date, results[0].snapshots[-1].date]
        fig.add_trace(go.Scatter(
            x=dates, y=[1_000_000, 1_000_000],
            mode="lines", name="기준 (100만원)",
            line=dict(dash="dot", color="#6b7280", width=1),
        ))

    fig.update_layout(
        title=dict(text="자산 성장 곡선 (100만원 기준)", font=dict(size=15, color="#d1d5db")),
        xaxis_title=dict(text="년도", font=_AXIS_TITLE_FONT),
        yaxis_title=dict(text="평가 금액 (원)", font=_AXIS_TITLE_FONT),
        yaxis_tickformat=",",
        hovermode="x unified",
        dragmode="zoom",
        legend=LEGEND_STYLE,
        height=420,
        margin=dict(l=50, r=20, t=50, b=50),
        **PLOTLY_LAYOUT,
    )

    st.plotly_chart(fig, use_container_width=True, config=TOUCH_CONFIG)


def render_trade_stats_table(
    strategy_stats: list[tuple[str, TradeStats]],
) -> None:
    """매매 성과 통계 테이블."""
    if not strategy_stats:
        return

    rows = []
    for name, s in strategy_stats:
        rows.append({
            "전략": name,
            "총 매매": f"{s.total_trades}회",
            "롱/숏": f"{s.long_trades}/{s.short_trades}",
            "승률": format_percent(s.win_rate),
            "평균 수익률": format_percent(s.avg_win_pct),
            "평균 손실률": format_percent(s.avg_loss_pct),
            "P.Factor": format_number(s.profit_factor, 2),
            "기대값": format_krw(s.expectancy),
            "보유일": f"{s.avg_holding_days:.1f}일",
        })

    df = pd.DataFrame(rows)
    st.subheader("매매 전략 성과 분석")
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_trade_pnl_chart(
    strategy_name: str,
    trades: list[TradeRecord],
) -> None:
    """개별 매매 손익 바 차트."""
    if not trades:
        return

    pnls = [t.pnl for t in trades]
    colors = ["#34d399" if p > 0 else "#f87171" for p in pnls]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=list(range(1, len(trades) + 1)),
        y=pnls,
        marker_color=colors,
        marker_line_width=0,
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

    fig.add_hline(y=0, line_dash="dot", line_color="#6b7280", line_width=1)

    fig.update_layout(
        title=dict(text=f"{strategy_name} — 매매별 손익", font=dict(size=14, color="#d1d5db")),
        xaxis_title=dict(text="매매 번호 (#)", font=_AXIS_TITLE_FONT),
        yaxis_title=dict(text="손익 (원)", font=_AXIS_TITLE_FONT),
        yaxis_tickformat=",",
        dragmode="zoom",
        height=320,
        margin=dict(l=50, r=20, t=45, b=50),
        showlegend=False,
        **PLOTLY_LAYOUT,
    )

    st.plotly_chart(fig, use_container_width=True, config=TOUCH_CONFIG)


def render_trade_log(
    strategy_name: str,
    trades: list[TradeRecord],
) -> None:
    """개별 매매 기록 테이블."""
    if not trades:
        return

    with st.expander(f"{strategy_name} — 매매 기록 ({len(trades)}건)", expanded=False):
        rows = []
        for i, t in enumerate(trades, 1):
            rows.append({
                "#": i,
                "방향": t.direction,
                "진입일": str(t.entry_date),
                "청산일": str(t.exit_date),
                "진입가": format_krw(t.entry_price),
                "청산가": format_krw(t.exit_price),
                "손익": format_krw(t.pnl),
                "수익률": format_percent(t.return_pct),
                "보유일": f"{t.holding_days}일",
            })
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

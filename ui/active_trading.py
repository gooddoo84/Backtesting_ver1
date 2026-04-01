from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from engine.portfolio import BacktestResult
from engine.trade_analyzer import TradeRecord, TradeStats
from ui.styles import PLOTLY_LAYOUT, STRATEGY_COLORS
from utils.formatting import format_krw, format_number, format_percent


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
        color = STRATEGY_COLORS.get(result.strategy_id, "#c9d1d9")

        fig.add_trace(go.Scatter(
            x=dates, y=values,
            mode="lines",
            name=result.strategy_name,
            line=dict(color=color, width=2),
            hovertemplate="%{x}<br>%{fullData.name}: %{y:,.0f}원<extra></extra>",
        ))

    # 기준선
    if results and results[0].snapshots:
        dates = [results[0].snapshots[0].date, results[0].snapshots[-1].date]
        fig.add_trace(go.Scatter(
            x=dates, y=[1_000_000, 1_000_000],
            mode="lines", name="기준 (100만원)",
            line=dict(dash="dot", color="#484f58", width=1),
        ))

    fig.update_layout(
        title=dict(text="자산 성장 곡선 (100만원 기준)", font=dict(size=15)),
        xaxis_title="",
        yaxis_title="평가 금액 (원)",
        yaxis_tickformat=",",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=420,
        margin=dict(l=50, r=20, t=50, b=40),
        **PLOTLY_LAYOUT,
    )

    st.plotly_chart(fig, use_container_width=True)


def render_trade_stats_table(
    strategy_stats: list[tuple[str, TradeStats]],
) -> None:
    """매매 성과 통계 HTML 테이블."""
    if not strategy_stats:
        return

    rows_html = ""
    for name, s in strategy_stats:
        wr_cls = "td-positive" if s.win_rate > 50 else "td-negative" if s.win_rate < 50 else ""
        pf_cls = "td-positive" if s.profit_factor > 1 else "td-negative"

        rows_html += f"""
        <tr>
            <td>{name}</td>
            <td>{s.total_trades}회</td>
            <td>{s.long_trades}/{s.short_trades}</td>
            <td class="{wr_cls}">{format_percent(s.win_rate)}</td>
            <td class="td-positive">{format_percent(s.avg_win_pct)}</td>
            <td class="td-negative">{format_percent(s.avg_loss_pct)}</td>
            <td class="{pf_cls}">{format_number(s.profit_factor, 2)}</td>
            <td>{format_krw(s.expectancy)}</td>
            <td>{s.avg_holding_days:.1f}일</td>
        </tr>
        """

    st.markdown(f"""
    <table class="styled-table">
        <thead>
            <tr>
                <th>전략</th>
                <th>매매수</th>
                <th>롱/숏</th>
                <th>승률</th>
                <th>평균 수익률</th>
                <th>평균 손실률</th>
                <th>P.Factor</th>
                <th>기대값</th>
                <th>보유일</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
    """, unsafe_allow_html=True)


def render_trade_pnl_chart(
    strategy_name: str,
    trades: list[TradeRecord],
) -> None:
    """개별 매매 손익 바 차트."""
    if not trades:
        return

    pnls = [t.pnl for t in trades]
    colors = ["#3fb950" if p > 0 else "#f85149" for p in pnls]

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

    fig.add_hline(y=0, line_dash="dot", line_color="#484f58", line_width=1)

    fig.update_layout(
        title=dict(text=f"{strategy_name} — 매매별 손익", font=dict(size=14)),
        xaxis_title="매매 #",
        yaxis_title="손익 (원)",
        yaxis_tickformat=",",
        height=320,
        margin=dict(l=50, r=20, t=45, b=40),
        showlegend=False,
        **PLOTLY_LAYOUT,
    )

    st.plotly_chart(fig, use_container_width=True)


def render_trade_log(
    strategy_name: str,
    trades: list[TradeRecord],
) -> None:
    """개별 매매 기록 테이블 (접을 수 있는 expander)."""
    if not trades:
        return

    with st.expander(f"{strategy_name} — 매매 기록 ({len(trades)}건)", expanded=False):
        rows_html = ""
        for i, t in enumerate(trades, 1):
            pnl_cls = "td-positive" if t.pnl > 0 else "td-negative"
            rows_html += f"""
            <tr>
                <td style="text-align:center;">{i}</td>
                <td style="text-align:center;">{t.direction}</td>
                <td>{t.entry_date}</td>
                <td>{t.exit_date}</td>
                <td>{format_krw(t.entry_price)}</td>
                <td>{format_krw(t.exit_price)}</td>
                <td class="{pnl_cls}">{format_krw(t.pnl)}</td>
                <td class="{pnl_cls}">{format_percent(t.return_pct)}</td>
                <td style="text-align:center;">{t.holding_days}일</td>
            </tr>
            """

        st.markdown(f"""
        <table class="styled-table">
            <thead>
                <tr>
                    <th style="text-align:center;">#</th>
                    <th style="text-align:center;">방향</th>
                    <th>진입일</th>
                    <th>청산일</th>
                    <th>진입가</th>
                    <th>청산가</th>
                    <th>손익</th>
                    <th>수익률</th>
                    <th style="text-align:center;">보유일</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
        """, unsafe_allow_html=True)

from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from engine.portfolio import BacktestResult
from ui.styles import BENCHMARK_COLOR, LEGEND_STYLE, PLOTLY_LAYOUT, STRATEGY_COLORS

# 축 제목 흰색 스타일
_AXIS_TITLE_FONT = dict(color="#ffffff", size=12)


def render_cumulative_return_chart(
    results: list[BacktestResult],
    benchmark_result: Optional[BacktestResult] = None,
) -> None:
    """누적 수익률 비교 그래프."""
    fig = go.Figure()

    for result in results:
        dates = [s.date for s in result.snapshots]
        returns = [s.cumulative_return for s in result.snapshots]
        color = STRATEGY_COLORS.get(result.strategy_id, "#ffffff")
        fig.add_trace(go.Scatter(
            x=dates, y=returns,
            mode="lines",
            name=result.strategy_name,
            line=dict(color=color, width=2.5),
            hovertemplate="%{x}<br>%{fullData.name}: %{y:+.2f}%<extra></extra>",
        ))

    if benchmark_result and benchmark_result.snapshots:
        dates = [s.date for s in benchmark_result.snapshots]
        returns = [s.cumulative_return for s in benchmark_result.snapshots]
        fig.add_trace(go.Scatter(
            x=dates, y=returns,
            mode="lines",
            name=benchmark_result.strategy_name,
            line=dict(dash="dash", color=BENCHMARK_COLOR, width=1.5),
            hovertemplate="%{x}<br>%{fullData.name}: %{y:+.2f}%<extra></extra>",
        ))

    fig.add_hline(y=0, line_dash="dot", line_color="#6b7280", line_width=1)

    fig.update_layout(
        title=dict(text="누적 수익률 비교", font=dict(size=15, color="#ffffff")),
        xaxis_title=dict(text="년도", font=_AXIS_TITLE_FONT),
        yaxis_title=dict(text="수익률 (%)", font=_AXIS_TITLE_FONT),
        yaxis_ticksuffix="%",
        hovermode="x unified",
        legend=LEGEND_STYLE,
        height=480,
        margin=dict(l=50, r=20, t=50, b=50),
        **PLOTLY_LAYOUT,
    )

    st.plotly_chart(fig, use_container_width=True)


def render_donchian_channel_chart(
    prices: pd.DataFrame,
    period: int = 18,
) -> None:
    """돈치안 채널 (Upper/Lower) + 종가 그래프. 핀치 줌 가능."""
    close = prices["Close"]
    high = prices["High"]
    low = prices["Low"]

    donchian_upper = high.rolling(window=period).max()
    donchian_lower = low.rolling(window=period).min()

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=donchian_upper.index, y=donchian_upper.values,
        mode="lines", name=f"Upper ({period}일)",
        line=dict(color="#6ee7b7", width=1),
    ))

    fig.add_trace(go.Scatter(
        x=donchian_lower.index, y=donchian_lower.values,
        mode="lines", name=f"Lower ({period}일)",
        line=dict(color="#34d399", width=1),
        fill="tonexty", fillcolor="rgba(52,211,153,0.06)",
    ))

    fig.add_trace(go.Scatter(
        x=close.index, y=close.values,
        mode="lines", name="종가",
        line=dict(color="#60a5fa", width=1.8),
    ))

    fig.update_layout(
        title=dict(text=f"돈치안 채널 ({period}일)", font=dict(size=15, color="#ffffff")),
        xaxis_title=dict(text="년도", font=_AXIS_TITLE_FONT),
        yaxis_title=dict(text="가격 (원)", font=_AXIS_TITLE_FONT),
        yaxis_tickformat=",",
        hovermode="x unified",
        legend=LEGEND_STYLE,
        height=400,
        margin=dict(l=50, r=20, t=50, b=50),
        **PLOTLY_LAYOUT,
    )

    # 핀치 줌 활성화 (터치 디바이스 대응)
    config = dict(
        scrollZoom=True,
        displayModeBar=True,
        modeBarButtonsToAdd=["zoom2d", "pan2d", "resetScale2d"],
    )
    st.plotly_chart(fig, use_container_width=True, config=config)

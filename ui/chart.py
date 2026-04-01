# Design Ref: §4.8 — Plotly 인터랙티브 누적 수익률 비교 그래프
# Plan SC: 누적 수익률 그래프가 선택된 전략 + S&P 500을 동시 표시

from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from engine.portfolio import BacktestResult


def render_cumulative_return_chart(
    results: list[BacktestResult],
    benchmark_result: Optional[BacktestResult] = None,
) -> None:
    """
    Plotly 인터랙티브 누적 수익률 비교 그래프를 렌더링한다.

    - 각 전략별 선 (색상 자동 할당)
    - S&P 500 벤치마크 선 (점선, 회색)
    - 호버 시 날짜/전략명/수익률 표시
    - 범례 클릭으로 전략 on/off
    """
    fig = go.Figure()

    # 전략별 그래프 추가
    for result in results:
        dates = [s.date for s in result.snapshots]
        returns = [s.cumulative_return for s in result.snapshots]
        fig.add_trace(go.Scatter(
            x=dates,
            y=returns,
            mode="lines",
            name=result.strategy_name,
            hovertemplate="%{x}<br>%{fullData.name}: %{y:.2f}%<extra></extra>",
        ))

    # 벤치마크 그래프 (점선, 회색)
    if benchmark_result and benchmark_result.snapshots:
        dates = [s.date for s in benchmark_result.snapshots]
        returns = [s.cumulative_return for s in benchmark_result.snapshots]
        fig.add_trace(go.Scatter(
            x=dates,
            y=returns,
            mode="lines",
            name=benchmark_result.strategy_name,
            line=dict(dash="dash", color="gray"),
            hovertemplate="%{x}<br>%{fullData.name}: %{y:.2f}%<extra></extra>",
        ))

    fig.update_layout(
        title="📈 누적 수익률 비교",
        xaxis_title="날짜",
        yaxis_title="누적 수익률 (%)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=500,
    )

    st.plotly_chart(fig, use_container_width=True)


def render_donchian_channel_chart(
    prices: pd.DataFrame,
    period: int = 18,
) -> None:
    """
    돈치안 채널 (Upper/Lower) + 종가 그래프를 렌더링한다.

    Upper: 최근 N일 최고가
    Lower: 최근 N일 최저가
    """
    close = prices["Close"]
    high = prices["High"]
    low = prices["Low"]

    donchian_upper = high.rolling(window=period).max()
    donchian_lower = low.rolling(window=period).min()

    fig = go.Figure()

    # 종가
    fig.add_trace(go.Scatter(
        x=close.index, y=close.values,
        mode="lines", name="종가",
        line=dict(color="#2196F3", width=1.5),
    ))

    # 상단 밴드
    fig.add_trace(go.Scatter(
        x=donchian_upper.index, y=donchian_upper.values,
        mode="lines", name=f"Donchian Upper ({period}일)",
        line=dict(color="#F44336", width=1, dash="dash"),
    ))

    # 하단 밴드
    fig.add_trace(go.Scatter(
        x=donchian_lower.index, y=donchian_lower.values,
        mode="lines", name=f"Donchian Lower ({period}일)",
        line=dict(color="#4CAF50", width=1, dash="dash"),
        fill="tonexty", fillcolor="rgba(76,175,80,0.1)",
    ))

    fig.update_layout(
        title=f"📊 돈치안 채널 ({period}일)",
        xaxis_title="날짜",
        yaxis_title="가격",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=400,
    )

    st.plotly_chart(fig, use_container_width=True)

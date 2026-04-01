from __future__ import annotations

import streamlit as st

from engine.portfolio import BacktestResult
from ui.styles import STRATEGY_COLORS
from utils.formatting import format_krw, format_number, format_percent


def _val_class(value: float) -> str:
    if value > 0:
        return "td-positive"
    if value < 0:
        return "td-negative"
    return ""


def render_summary_table(results: list[BacktestResult]) -> None:
    """HTML 기반 스타일드 요약 테이블."""
    if not results:
        return

    rows_html = ""
    for r in results:
        color = STRATEGY_COLORS.get(r.strategy_id, "#8b949e")
        ret_cls = _val_class(r.cumulative_return)
        cagr_cls = _val_class(r.cagr)

        rows_html += f"""
        <tr>
            <td>
                <span style="display:inline-block;width:8px;height:8px;border-radius:50%;
                             background:{color};margin-right:0.5rem;vertical-align:middle;"></span>
                {r.strategy_name}
            </td>
            <td>{format_krw(r.total_invested)}</td>
            <td>{format_krw(r.final_value)}</td>
            <td class="{ret_cls}">{format_percent(r.cumulative_return)}</td>
            <td class="{cagr_cls}">{format_percent(r.cagr)}</td>
            <td class="td-negative">{format_percent(r.mdd)}</td>
            <td>{format_number(r.trade_count)}회</td>
        </tr>
        """

    st.markdown(f"""
    <table class="styled-table">
        <thead>
            <tr>
                <th>전략</th>
                <th>총 투자금</th>
                <th>최종 평가</th>
                <th>수익률</th>
                <th>CAGR</th>
                <th>MDD</th>
                <th>매수</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
    """, unsafe_allow_html=True)

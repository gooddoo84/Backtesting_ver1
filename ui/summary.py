from __future__ import annotations

import pandas as pd
import streamlit as st

from engine.portfolio import BacktestResult
from utils.formatting import format_krw, format_number, format_percent


def render_summary_table(results: list[BacktestResult]) -> None:
    """전략별 요약 지표 테이블."""
    if not results:
        return

    rows = []
    for r in results:
        rows.append({
            "전략": r.strategy_name,
            "총 투자금": format_krw(r.total_invested),
            "최종 평가": format_krw(r.final_value),
            "수익률": format_percent(r.cumulative_return),
            "CAGR": format_percent(r.cagr),
            "최대낙폭(MDD)": format_percent(-r.mdd) if r.mdd > 0 else format_percent(r.mdd),
            "매수 횟수": format_number(r.trade_count),
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

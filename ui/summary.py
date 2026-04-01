from __future__ import annotations

# Design Ref: §4.9 — 요약 지표 테이블
# Plan SC: 요약 지표 테이블이 한국식 숫자 포맷으로 정상 출력

import pandas as pd
import streamlit as st

from engine.portfolio import BacktestResult
from utils.formatting import format_krw, format_number, format_percent


def render_summary_table(results: list[BacktestResult]) -> None:
    """
    요약 지표 테이블을 Streamlit DataFrame으로 렌더링한다.

    컬럼: 전략명 | 총 투자금 | 최종 평가금액 | 누적 수익률 | CAGR | MDD | 매수 횟수
    """
    if not results:
        st.info("전략을 선택하면 요약 지표가 표시됩니다.")
        return

    rows = []
    for r in results:
        rows.append({
            "전략": r.strategy_name,
            "총 투자금": format_krw(r.total_invested),
            "최종 평가금액": format_krw(r.final_value),
            "누적 수익률": format_percent(r.cumulative_return),
            "CAGR": format_percent(r.cagr),
            "MDD": format_percent(r.mdd),
            "매수 횟수": format_number(r.trade_count),
        })

    df = pd.DataFrame(rows)
    st.subheader("📋 전략별 요약 지표")
    st.dataframe(df, use_container_width=True, hide_index=True)

from __future__ import annotations

import streamlit as st

from macro.chatbot import answer_question


def render_chat_tab() -> None:
    """분석 Chat Bot 탭."""
    st.markdown(
        '<div style="font-size:0.85rem;color:#9ca3af;margin-bottom:0.5rem;">'
        '국면분석 및 유사패턴 분석 데이터를 기반으로 질문에 답변합니다.</div>',
        unsafe_allow_html=True,
    )

    # 대화 기록
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # 이전 대화 표시
    for role, msg in st.session_state.chat_history:
        if role == "user":
            with st.chat_message("user"):
                st.write(msg)
        else:
            with st.chat_message("assistant", avatar="🤖"):
                st.write(msg)

    # 입력
    user_input = st.chat_input("질문을 입력하세요 (예: 추천 포트폴리오는?)")

    if user_input:
        # 사용자 메시지 표시
        with st.chat_message("user"):
            st.write(user_input)

        # 분석 데이터 로드
        macro_score = None
        axis_scores = None
        regime = None
        regime_alloc = None

        try:
            from macro.data_loader import load_all_macro_data
            from macro.macro_engine import calculate_axis_scores, calculate_macro_score, determine_regime
            from macro.allocation_engine import recommend_allocation, calculate_asset_scores

            macro_data = load_all_macro_data()
            axis_scores = calculate_axis_scores(macro_data)
            macro_score = calculate_macro_score(axis_scores)
            regime = determine_regime(macro_score, axis_scores, macro_data, 21)
            asset_scores = calculate_asset_scores(axis_scores)
            regime_alloc = recommend_allocation(asset_scores)
        except Exception:
            pass

        similar_matches = st.session_state.get("sim_matches")
        combined_alloc = st.session_state.get("sim_combined_alloc")
        weighted_returns = st.session_state.get("sim_weighted_returns")

        response = answer_question(
            user_input,
            macro_score=macro_score,
            axis_scores=axis_scores,
            regime=regime,
            allocation=regime_alloc,
            similar_matches=similar_matches,
            combined_alloc=combined_alloc,
            weighted_returns=weighted_returns,
        )

        # 봇 응답 표시
        with st.chat_message("assistant", avatar="🤖"):
            st.write(response)

        # 기록 저장
        st.session_state.chat_history.append(("user", user_input))
        st.session_state.chat_history.append(("assistant", response))

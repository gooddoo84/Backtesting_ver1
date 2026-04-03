from __future__ import annotations

import os

from macro.config import ASSETS, AXIS_NAMES


def _get_gemini_key() -> str | None:
    """Gemini API 키 탐색."""
    try:
        import streamlit as st
        return st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError, AttributeError, ImportError):
        return os.environ.get("GEMINI_API_KEY")


def _build_system_context(
    macro_score, axis_scores, regime, allocation,
    similar_matches, combined_alloc, weighted_returns,
) -> str:
    """분석 데이터를 LLM 시스템 프롬프트로 변환."""
    parts = ["당신은 K-올웨더 포트폴리오 투자 분석 AI 어시스턴트입니다.",
             "아래는 현재 분석 데이터입니다. 이 데이터를 기반으로 한국어로 답변하세요.",
             "투자 조언이 아닌 참고 정보임을 항상 언급하세요.\n"]

    if macro_score is not None:
        parts.append(f"[Macro Score] {macro_score:.1f}/100")

    if axis_scores and isinstance(axis_scores, dict):
        parts.append("[4축 점수]")
        for axis, score in axis_scores.items():
            parts.append(f"  {AXIS_NAMES.get(axis, axis)}: {score:.0f}")

    if regime and isinstance(regime, dict):
        parts.append(f"[국면] {regime.get('label', regime.get('primary', ''))}")
        probs = regime.get("probabilities", {})
        if probs:
            top = sorted(probs.items(), key=lambda x: x[1], reverse=True)[:3]
            parts.append(f"  확률: {', '.join(f'{k} {v:.0f}%' for k, v in top)}")
        drivers = regime.get("drivers", [])
        if drivers:
            parts.append(f"  드라이버: {'; '.join(drivers)}")

    alloc = combined_alloc or allocation
    if alloc and isinstance(alloc, dict):
        parts.append("[추천 포트폴리오]")
        for asset_id, pct in sorted(alloc.items(), key=lambda x: x[1], reverse=True):
            name = ASSETS.get(asset_id, {}).get("name", asset_id)
            ret = ""
            if weighted_returns and isinstance(weighted_returns, dict) and asset_id in weighted_returns:
                r = weighted_returns[asset_id]
                if r is not None:
                    ret = f" (예상 {r:+.1f}%)"
            parts.append(f"  {name}: {pct:.1f}%{ret}")

    if similar_matches and isinstance(similar_matches, list):
        parts.append(f"[유사 패턴] {len(similar_matches)}건 발견")
        for i, m in enumerate(similar_matches[:3], 1):
            parts.append(f"  #{i}: {m.get('start_date')} ~ {m.get('end_date')} (유사도 {m.get('similarity', 0):.0f}%)")

    parts.append("\n[K-올웨더 자산군]")
    for asset_id, meta in ASSETS.items():
        parts.append(f"  {meta['name']} ({meta['ticker']})")

    return "\n".join(parts)


def _ask_gemini(question: str, system_context: str) -> str | None:
    """Google Gemini API 호출. 실패 시 None."""
    api_key = _get_gemini_key()
    if not api_key:
        return None

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")
        response = model.generate_content(
            f"{system_context}\n\n사용자 질문: {question}",
            generation_config=genai.GenerationConfig(
                max_output_tokens=500,
                temperature=0.7,
            ),
        )
        if response and response.text:
            return response.text.strip()
    except Exception:
        pass
    return None


def answer_question(
    question: str,
    macro_score: float | None = None,
    axis_scores: dict | None = None,
    regime: dict | None = None,
    allocation: dict | None = None,
    similar_matches: list | None = None,
    combined_alloc: dict | None = None,
    weighted_returns: dict | None = None,
) -> str:
    """LLM 우선, 실패 시 규칙 기반 폴백."""
    try:
        # Gemini 시도
        context = _build_system_context(
            macro_score, axis_scores, regime, allocation,
            similar_matches, combined_alloc, weighted_returns,
        )
        llm_answer = _ask_gemini(question, context)
        if llm_answer:
            return llm_answer

        # 폴백: 규칙 기반
        return _rule_based_answer(
            question, macro_score, axis_scores, regime,
            allocation, similar_matches, combined_alloc, weighted_returns,
        )
    except Exception:
        return "답변 생성 중 오류가 발생했습니다. 다른 질문을 해보세요."


def _rule_based_answer(
    question, macro_score, axis_scores, regime,
    allocation, similar_matches, combined_alloc, weighted_returns,
) -> str:
    """키워드 기반 폴백 답변."""
    q = question.lower().strip().replace(" ", "")

    asset_keywords = {
        "kr_equity": ["한국", "코스피", "국내", "kodex"],
        "us_equity": ["미국", "sp500", "spy"],
        "bond": ["채권", "국채", "tlt"],
        "gold": ["금", "골드", "gld"],
        "cash": ["현금", "단기채", "shv"],
        "dollar": ["달러", "usd", "uup"],
    }

    asked_asset = None
    for asset_id, keywords in asset_keywords.items():
        if any(kw in q for kw in keywords):
            asked_asset = asset_id
            break

    buy_kw = ["추천", "포트폴리오", "비중", "사면", "매수", "오늘", "지금", "투자", "살까", "좋을까"]
    if any(k in q for k in buy_kw):
        return _fmt_allocation(combined_alloc, allocation, weighted_returns, regime)

    if asked_asset:
        return _fmt_asset(asked_asset, combined_alloc or allocation, weighted_returns, regime)

    if any(k in q for k in ["국면", "사이클", "경기", "매크로", "스코어", "상황"]):
        return _fmt_regime(macro_score, axis_scores, regime)

    if any(k in q for k in ["유사", "패턴", "과거", "비슷"]):
        return _fmt_similar(similar_matches)

    if any(k in q for k in ["리스크", "위험", "하락", "폭락"]):
        return _fmt_risk(axis_scores, regime)

    return (
        "분석 데이터에 대해 질문해주세요. 예시:\n"
        "- '오늘 뭘 사면 좋을까?'\n"
        "- '현재 국면은?'\n"
        "- '금에 투자해도 될까?'\n"
        "- '리스크는?'"
    )


def _fmt_allocation(combined_alloc, allocation, weighted_returns, regime) -> str:
    alloc = combined_alloc or allocation
    if not alloc:
        return "분석 데이터가 없습니다. 국면분석/유사패턴 탭을 먼저 실행해주세요."
    lines = []
    if regime and isinstance(regime, dict):
        lines.append(f"현재 {regime.get('label', '')} 국면 기반 추천:\n")
    for aid, pct in sorted(alloc.items(), key=lambda x: x[1], reverse=True):
        name = ASSETS.get(aid, {}).get("name", aid)
        ret = ""
        if weighted_returns and isinstance(weighted_returns, dict) and aid in weighted_returns:
            r = weighted_returns[aid]
            if r is not None:
                ret = f" (예상 {r:+.1f}%)"
        lines.append(f"  {name}: {pct:.1f}%{ret}")
    return "\n".join(lines)


def _fmt_asset(asset_id, alloc, weighted_returns, regime) -> str:
    name = ASSETS.get(asset_id, {}).get("name", asset_id)
    lines = [f"[{name}]"]
    if alloc and asset_id in alloc:
        lines.append(f"추천 비중: {alloc[asset_id]:.1f}%")
    if weighted_returns and isinstance(weighted_returns, dict) and asset_id in weighted_returns:
        r = weighted_returns[asset_id]
        if r is not None:
            lines.append(f"예상: {r:+.1f}%")
    if regime and isinstance(regime, dict):
        lines.append(f"국면: {regime.get('label', '')}")
    return "\n".join(lines)


def _fmt_regime(macro_score, axis_scores, regime) -> str:
    lines = []
    if regime and isinstance(regime, dict):
        lines.append(f"국면: {regime.get('label', '')}")
    if macro_score is not None:
        lines.append(f"Macro Score: {macro_score:.1f}/100")
    if axis_scores and isinstance(axis_scores, dict):
        for a, s in axis_scores.items():
            lines.append(f"  {AXIS_NAMES.get(a, a)}: {s:.0f}")
    return "\n".join(lines) if lines else "데이터 없음"


def _fmt_similar(matches) -> str:
    if not matches:
        return "유사 패턴 없음. 유사패턴분석 탭 실행 필요."
    lines = [f"유사 패턴 {len(matches)}건:"]
    for i, m in enumerate(matches, 1):
        lines.append(f"  #{i}: {m.get('start_date')} ~ {m.get('end_date')} ({m.get('similarity', 0):.0f}%)")
    return "\n".join(lines)


def _fmt_risk(axis_scores, regime) -> str:
    lines = []
    if axis_scores and isinstance(axis_scores, dict):
        r = axis_scores.get("risk", 50)
        lines.append(f"리스크 점수: {r:.0f}" + (" — 높은 리스크" if r < 30 else " — 중립" if r < 60 else " — 안정"))
    if regime and isinstance(regime, dict) and regime.get("primary") in ("Recession", "Slowdown"):
        lines.append("방어적 배분 권장")
    return "\n".join(lines) if lines else "리스크 데이터 없음"

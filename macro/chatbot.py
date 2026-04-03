from __future__ import annotations

from macro.config import ASSETS, AXIS_NAMES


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
    """분석 데이터 기반 Q&A."""
    try:
        return _route_question(
            question, macro_score, axis_scores, regime,
            allocation, similar_matches, combined_alloc, weighted_returns,
        )
    except Exception:
        return "답변 생성 중 오류가 발생했습니다. 다른 질문을 해보세요."


def _route_question(
    question, macro_score, axis_scores, regime,
    allocation, similar_matches, combined_alloc, weighted_returns,
) -> str:
    q = question.lower().strip().replace(" ", "")

    asset_keywords = {
        "kr_equity": ["한국", "코스피", "국내", "한국주식", "kodex"],
        "us_equity": ["미국", "sp500", "s&p", "미국주식", "spy"],
        "bond": ["채권", "국채", "tlt", "장기채"],
        "gold": ["금", "골드", "gld"],
        "cash": ["현금", "단기채", "머니마켓", "shv"],
        "dollar": ["달러", "usd", "환율", "uup"],
    }

    asked_asset = None
    for asset_id, keywords in asset_keywords.items():
        for kw in keywords:
            if kw in q:
                asked_asset = asset_id
                break
        if asked_asset:
            break

    # 추천 / 매수 / 포트폴리오
    buy_keywords = ["추천", "포트폴리오", "비중", "어떻게", "뭘사", "뭘 사", "사면", "매수",
                     "배분", "종합", "오늘", "지금", "투자", "살까", "좋을까", "괜찮"]
    if any(k in q for k in buy_keywords):
        return _answer_allocation(combined_alloc, allocation, weighted_returns, regime)

    if asked_asset:
        return _answer_asset(asked_asset, allocation, combined_alloc, weighted_returns, regime)

    if any(k in q for k in ["국면", "사이클", "경기", "매크로", "스코어", "점수", "상황"]):
        return _answer_regime(macro_score, axis_scores, regime)

    if any(k in q for k in ["유사", "패턴", "과거", "비슷", "역사"]):
        return _answer_similar(similar_matches)

    if any(k in q for k in ["리스크", "위험", "주의", "조심", "하락", "폭락"]):
        return _answer_risk(axis_scores, regime)

    for axis_key, axis_name in AXIS_NAMES.items():
        if axis_name.replace(" ", "") in q:
            return _answer_axis(axis_key, axis_scores)

    return (
        "분석 데이터에 대해 질문해주세요. 예시:\n"
        "- '오늘 뭘 사면 좋을까?'\n"
        "- '현재 국면은?'\n"
        "- '금에 투자해도 될까?'\n"
        "- '유사 패턴 결과는?'\n"
        "- '리스크는?'"
    )


def _answer_allocation(combined_alloc, allocation, weighted_returns, regime) -> str:
    alloc = combined_alloc or allocation
    if not alloc:
        return "아직 분석 데이터가 없습니다. 국면분석 또는 유사패턴분석 탭을 먼저 실행해주세요."

    lines = []
    regime_name = ""
    if regime and isinstance(regime, dict):
        regime_name = regime.get("label", regime.get("primary", ""))
    if regime_name:
        lines.append(f"현재 {regime_name} 국면 기반 추천입니다.\n")

    sorted_alloc = sorted(alloc.items(), key=lambda x: x[1], reverse=True)
    for asset_id, pct in sorted_alloc:
        name = ASSETS.get(asset_id, {}).get("name", asset_id)
        ret_str = ""
        if weighted_returns and isinstance(weighted_returns, dict) and asset_id in weighted_returns:
            r = weighted_returns[asset_id]
            if r is not None:
                ret_str = f" (예상 {r:+.1f}%)"
        lines.append(f"  {name}: {pct:.1f}%{ret_str}")

    top_name = ASSETS.get(sorted_alloc[0][0], {}).get("name", "")
    bottom_name = ASSETS.get(sorted_alloc[-1][0], {}).get("name", "")
    lines.append(f"\n{top_name} 비중 최대, {bottom_name} 비중 최소입니다.")

    return "\n".join(lines)


def _answer_asset(asset_id, allocation, combined_alloc, weighted_returns, regime) -> str:
    name = ASSETS.get(asset_id, {}).get("name", asset_id)
    lines = [f"[{name} 분석]"]

    alloc = combined_alloc or allocation
    if alloc and isinstance(alloc, dict) and asset_id in alloc:
        lines.append(f"추천 비중: {alloc[asset_id]:.1f}%")

    if weighted_returns and isinstance(weighted_returns, dict) and asset_id in weighted_returns:
        r = weighted_returns[asset_id]
        if r is not None:
            direction = "상승" if r > 0 else "하락" if r < 0 else "보합"
            lines.append(f"유사 패턴 기반 예상: {r:+.1f}% ({direction})")

    if regime and isinstance(regime, dict):
        lines.append(f"현재 국면: {regime.get('label', '')}")

    if len(lines) == 1:
        lines.append("분석 데이터가 부족합니다. 국면분석/유사패턴 탭을 먼저 실행해주세요.")

    return "\n".join(lines)


def _answer_regime(macro_score, axis_scores, regime) -> str:
    lines = []
    if regime and isinstance(regime, dict):
        lines.append(f"현재 국면: {regime.get('label', regime.get('primary', ''))}")
        probs = regime.get("probabilities")
        if probs and isinstance(probs, dict):
            top3 = sorted(probs.items(), key=lambda x: x[1], reverse=True)[:3]
            lines.append("확률 분포:")
            for name, prob in top3:
                lines.append(f"  {name}: {prob:.0f}%")

    if macro_score is not None:
        lines.append(f"\nMacro Score: {macro_score:.1f} / 100")

    if axis_scores and isinstance(axis_scores, dict):
        lines.append("4축 점수:")
        for axis, score in axis_scores.items():
            name = AXIS_NAMES.get(axis, axis)
            lines.append(f"  {name}: {score:.0f}")

    if regime and isinstance(regime, dict) and regime.get("drivers"):
        lines.append("\n핵심 드라이버:")
        for d in regime["drivers"]:
            lines.append(f"  - {d}")

    return "\n".join(lines) if lines else "국면 분석 데이터가 없습니다. 국면분석 탭을 먼저 확인해주세요."


def _answer_similar(similar_matches) -> str:
    if not similar_matches:
        return "유사 패턴 분석 결과가 없습니다. 유사패턴분석 탭을 먼저 실행해주세요."

    lines = [f"유사 패턴 {len(similar_matches)}건 발견:\n"]
    for i, m in enumerate(similar_matches, 1):
        lines.append(f"  #{i}: {m.get('start_date', '?')} ~ {m.get('end_date', '?')} (유사도 {m.get('similarity', 0):.0f}%)")

    sims = [m.get("similarity", 0) for m in similar_matches]
    avg_sim = sum(sims) / len(sims) if sims else 0
    lines.append(f"\n평균 유사도: {avg_sim:.0f}%")

    if avg_sim >= 70:
        lines.append("높은 유사도 — 과거 패턴과 상당히 비슷합니다.")
    elif avg_sim >= 50:
        lines.append("중간 유사도 — 참고할 만한 수준입니다.")
    else:
        lines.append("낮은 유사도 — 현재 상황이 독특할 수 있습니다.")

    return "\n".join(lines)


def _answer_risk(axis_scores, regime) -> str:
    lines = ["[리스크 분석]"]

    if axis_scores and isinstance(axis_scores, dict):
        risk = axis_scores.get("risk", 50)
        if risk < 30:
            lines.append(f"리스크 점수: {risk:.0f} — 높은 리스크. VIX/Credit Spread 상승 중.")
        elif risk < 60:
            lines.append(f"리스크 점수: {risk:.0f} — 중립적 리스크.")
        else:
            lines.append(f"리스크 점수: {risk:.0f} — 낮은 리스크. 안정적.")

        rates = axis_scores.get("rates", 50)
        if rates < 30:
            lines.append(f"금리 점수: {rates:.0f} — 고금리 부담.")

        liquidity = axis_scores.get("liquidity", 50)
        if liquidity < 30:
            lines.append(f"유동성 점수: {liquidity:.0f} — 유동성 위축. 주의.")

    if regime and isinstance(regime, dict):
        primary = regime.get("primary", "")
        if primary in ("Recession", "Slowdown"):
            lines.append("경기 둔화/침체 국면 — 방어적 자산(현금, 달러, 금) 비중 확대 권장.")
        elif primary == "Late Cycle":
            lines.append("후기 사이클 — 과열 리스크. 리밸런싱 고려.")

    return "\n".join(lines)


def _answer_axis(axis_key, axis_scores) -> str:
    if not axis_scores or not isinstance(axis_scores, dict) or axis_key not in axis_scores:
        return f"{AXIS_NAMES.get(axis_key, '')} 데이터가 없습니다."

    score = axis_scores[axis_key]
    name = AXIS_NAMES[axis_key]

    if score >= 70:
        level = "매우 우호적"
    elif score >= 50:
        level = "양호"
    elif score >= 30:
        level = "취약"
    else:
        level = "매우 취약"

    return f"{name} 점수: {score:.0f}/100 ({level})\n10년 백분위 기준으로 현재 {name} 환경이 {level}합니다."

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
    """분석 데이터 기반 Q&A. 키워드 매칭으로 답변 생성."""
    q = question.lower().strip()

    # 자산별 키워드 매핑
    asset_keywords = {
        "kr_equity": ["한국", "코스피", "국내", "한국주식", "kodex"],
        "us_equity": ["미국", "sp500", "s&p", "미국주식", "spy"],
        "bond": ["채권", "국채", "tlt", "장기채"],
        "gold": ["금", "골드", "gld"],
        "cash": ["현금", "단기채", "머니마켓", "shv"],
        "dollar": ["달러", "usd", "환율", "uup"],
    }

    # 특정 자산에 대한 질문인지 확인
    asked_asset = None
    for asset_id, keywords in asset_keywords.items():
        for kw in keywords:
            if kw in q:
                asked_asset = asset_id
                break
        if asked_asset:
            break

    # ── 종합 추천 / 포트폴리오 질문 ──
    if any(k in q for k in ["추천", "포트폴리오", "비중", "어떻게", "뭘 사", "뭘사", "배분", "종합"]):
        return _answer_allocation(combined_alloc, allocation, weighted_returns, regime)

    # ── 특정 자산 질문 ──
    if asked_asset:
        return _answer_asset(asked_asset, allocation, combined_alloc, weighted_returns, similar_matches, regime)

    # ── 국면 / 매크로 스코어 질문 ──
    if any(k in q for k in ["국면", "사이클", "경기", "매크로", "스코어", "점수"]):
        return _answer_regime(macro_score, axis_scores, regime)

    # ── 유사 패턴 질문 ──
    if any(k in q for k in ["유사", "패턴", "과거", "비슷", "역사"]):
        return _answer_similar(similar_matches)

    # ── 리스크 / 위험 질문 ──
    if any(k in q for k in ["리스크", "위험", "주의", "조심"]):
        return _answer_risk(axis_scores, regime)

    # ── 유동성 / 실물 / 금리 축 질문 ──
    for axis_key, axis_name in AXIS_NAMES.items():
        if axis_name in q:
            return _answer_axis(axis_key, axis_scores)

    # ── 기본 응답 ──
    return (
        "분석 데이터에 대해 질문해주세요. 예시:\n"
        "- '현재 국면은?'\n"
        "- '추천 포트폴리오는?'\n"
        "- '금에 투자해도 될까?'\n"
        "- '유사 패턴 결과는?'\n"
        "- '리스크는?'\n"
        "- '유동성 상황은?'"
    )


def _answer_allocation(combined_alloc, allocation, weighted_returns, regime) -> str:
    alloc = combined_alloc or allocation
    if not alloc:
        return "아직 분석 데이터가 없습니다. 유사패턴 분석을 먼저 실행해주세요."

    lines = []
    regime_name = regime.get("label", "") if regime else ""
    if regime_name:
        lines.append(f"현재 {regime_name} 국면 + 유사 패턴 분석 기반 종합 추천입니다.\n")

    sorted_alloc = sorted(alloc.items(), key=lambda x: x[1], reverse=True)
    for asset_id, pct in sorted_alloc:
        name = ASSETS[asset_id]["name"]
        ret_str = ""
        if weighted_returns and asset_id in weighted_returns:
            r = weighted_returns[asset_id]
            ret_str = f" (예상 수익률 {r:+.1f}%)"
        lines.append(f"  {name}: {pct:.1f}%{ret_str}")

    top = ASSETS[sorted_alloc[0][0]]["name"]
    bottom = ASSETS[sorted_alloc[-1][0]]["name"]
    lines.append(f"\n{top} 비중이 가장 높고, {bottom} 비중이 가장 낮습니다.")

    return "\n".join(lines)


def _answer_asset(asset_id, allocation, combined_alloc, weighted_returns, similar_matches, regime) -> str:
    name = ASSETS[asset_id]["name"]
    lines = [f"[{name} 분석]"]

    alloc = combined_alloc or allocation
    if alloc and asset_id in alloc:
        lines.append(f"추천 비중: {alloc[asset_id]:.1f}%")

    if weighted_returns and asset_id in weighted_returns:
        r = weighted_returns[asset_id]
        direction = "상승" if r > 0 else "하락" if r < 0 else "보합"
        lines.append(f"유사 패턴 기반 예상: {r:+.1f}% ({direction})")

    if similar_matches and len(similar_matches) > 0:
        positive = sum(1 for m in similar_matches if m.get("fwd_ret", {}).get(asset_id, {}).get("return_pct", 0) and m["fwd_ret"][asset_id]["return_pct"] > 0)
        total = len(similar_matches)
        if total > 0:
            lines.append(f"유사 구간 {total}건 중 {positive}건에서 상승")

    if regime:
        regime_name = regime.get("label", "")
        lines.append(f"현재 국면: {regime_name}")

    return "\n".join(lines)


def _answer_regime(macro_score, axis_scores, regime) -> str:
    lines = []
    if regime:
        lines.append(f"현재 국면: {regime.get('label', regime.get('primary', ''))}")
        probs = regime.get("probabilities", {})
        if probs:
            top3 = sorted(probs.items(), key=lambda x: x[1], reverse=True)[:3]
            lines.append("확률 분포:")
            for name, prob in top3:
                lines.append(f"  {name}: {prob:.0f}%")

    if macro_score is not None:
        lines.append(f"\nMacro Score: {macro_score:.1f} / 100")

    if axis_scores:
        lines.append("4축 점수:")
        for axis, score in axis_scores.items():
            name = AXIS_NAMES.get(axis, axis)
            lines.append(f"  {name}: {score:.0f}")

    if regime and regime.get("drivers"):
        lines.append("\n핵심 드라이버:")
        for d in regime["drivers"]:
            lines.append(f"  - {d}")

    return "\n".join(lines) if lines else "국면 분석 데이터가 없습니다."


def _answer_similar(similar_matches) -> str:
    if not similar_matches:
        return "유사 패턴 분석 결과가 없습니다."

    lines = [f"유사 패턴 {len(similar_matches)}건 발견:\n"]
    for i, m in enumerate(similar_matches, 1):
        lines.append(f"  #{i}: {m['start_date']} ~ {m['end_date']} (유사도 {m['similarity']:.0f}%)")

    avg_sim = sum(m["similarity"] for m in similar_matches) / len(similar_matches)
    lines.append(f"\n평균 유사도: {avg_sim:.0f}%")

    if avg_sim >= 70:
        lines.append("높은 유사도 — 과거 패턴이 현재와 상당히 비슷합니다.")
    elif avg_sim >= 50:
        lines.append("중간 유사도 — 참고할 만한 수준입니다.")
    else:
        lines.append("낮은 유사도 — 현재 패턴이 독특한 상황일 수 있습니다.")

    return "\n".join(lines)


def _answer_risk(axis_scores, regime) -> str:
    lines = ["[리스크 분석]"]

    if axis_scores:
        risk_score = axis_scores.get("risk", 50)
        if risk_score < 30:
            lines.append(f"리스크 점수: {risk_score:.0f} — 높은 리스크 환경. VIX/Credit Spread 상승 중.")
        elif risk_score < 60:
            lines.append(f"리스크 점수: {risk_score:.0f} — 중립적 리스크 환경.")
        else:
            lines.append(f"리스크 점수: {risk_score:.0f} — 낮은 리스크 환경. 안정적.")

        rates_score = axis_scores.get("rates", 50)
        if rates_score < 30:
            lines.append(f"금리 점수: {rates_score:.0f} — 고금리/실질금리 상승이 부담.")

        liquidity = axis_scores.get("liquidity", 50)
        if liquidity < 30:
            lines.append(f"유동성 점수: {liquidity:.0f} — 유동성 위축 구간. 주의 필요.")

    if regime:
        primary = regime.get("primary", "")
        if primary in ("Recession", "Slowdown"):
            lines.append("경기 둔화/침체 국면 — 방어적 자산(현금, 달러, 금) 비중 확대 권장.")
        elif primary == "Late Cycle":
            lines.append("후기 사이클 — 과열 리스크. 수익 실현 및 리밸런싱 고려.")

    return "\n".join(lines)


def _answer_axis(axis_key, axis_scores) -> str:
    if not axis_scores or axis_key not in axis_scores:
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

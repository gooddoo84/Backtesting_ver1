from __future__ import annotations

# Design Ref: S3.4 -- 자산 점수 + 비중 추천 + 자연어 해석

import math

from macro.config import (
    ASSETS,
    ASSET_SENSITIVITY,
    AXIS_NAMES,
    AXIS_WEIGHTS,
    REGIME_LABELS,
    RISK_PROFILES,
)


def calculate_asset_scores(axis_scores: dict[str, float]) -> dict[str, float]:
    """자산별 점수 (0~100). axis_scores x ASSET_SENSITIVITY -> 정규화."""
    axis_keys = list(AXIS_WEIGHTS.keys())
    raw: dict[str, float] = {}

    for asset_id, sensitivities in ASSET_SENSITIVITY.items():
        score = 0.0
        for i, axis in enumerate(axis_keys):
            ax_score = axis_scores.get(axis, 50.0)
            # 감응도 적용: 양수면 축 점수가 높을수록 유리, 음수면 반대
            if sensitivities[i] >= 0:
                score += ax_score * sensitivities[i]
            else:
                score += (100.0 - ax_score) * abs(sensitivities[i])
        raw[asset_id] = score

    # 0~100 정규화
    if not raw:
        return {}
    min_s = min(raw.values())
    max_s = max(raw.values())
    rng = max_s - min_s if max_s != min_s else 1.0
    return {k: round((v - min_s) / rng * 100, 1) for k, v in raw.items()}


def recommend_allocation(
    asset_scores: dict[str, float],
    risk_profile: str = "moderate",
) -> dict[str, float]:
    """비중 추천 (합=100%). softmax 정규화 + 최소 5% 보장."""
    profile = RISK_PROFILES.get(risk_profile, RISK_PROFILES["moderate"])

    # 리스크 성향 배율 적용
    adjusted: dict[str, float] = {}
    for asset_id, score in asset_scores.items():
        category = ASSETS[asset_id]["category"]
        multiplier = profile.get(category, 1.0)
        adjusted[asset_id] = score * multiplier

    # softmax -> 비중
    if not adjusted:
        return {}
    max_val = max(adjusted.values())
    exp_vals = {k: math.exp((v - max_val) / 20) for k, v in adjusted.items()}
    total = sum(exp_vals.values())
    raw_pct = {k: v / total * 100 for k, v in exp_vals.items()}

    # 최소 5% 보장
    n = len(raw_pct)
    min_pct = 5.0
    for k in raw_pct:
        if raw_pct[k] < min_pct:
            raw_pct[k] = min_pct

    # 재정규화 -> 합 100%
    total_pct = sum(raw_pct.values())
    return {k: round(v / total_pct * 100, 1) for k, v in raw_pct.items()}


def generate_explanation(
    regime: dict,
    axis_scores: dict[str, float],
    allocation: dict[str, float],
    risk_profile: str,
) -> str:
    """자연어 해석 생성."""
    primary = regime["primary"]
    label = regime.get("label", primary)
    drivers = regime.get("drivers", [])

    # 가장 높은 비중 자산 2개
    top_assets = sorted(allocation.items(), key=lambda x: x[1], reverse=True)[:2]
    top_names = [ASSETS[a[0]]["name"] for a in top_assets]

    # 가장 낮은 비중 자산
    bottom_asset = min(allocation.items(), key=lambda x: x[1])
    bottom_name = ASSETS[bottom_asset[0]]["name"]

    # 가장 높은/낮은 축
    best_axis = max(axis_scores.items(), key=lambda x: x[1])
    worst_axis = min(axis_scores.items(), key=lambda x: x[1])

    lines = [
        f"현재 {label} 국면으로 판단됩니다.",
    ]

    if drivers:
        lines.append(f"주요 근거: {drivers[0]}.")

    lines.append(
        f"{AXIS_NAMES[best_axis[0]]} 환경이 가장 우호적이고 (점수 {best_axis[1]:.0f}), "
        f"{AXIS_NAMES[worst_axis[0]]} 환경이 가장 취약합니다 (점수 {worst_axis[1]:.0f})."
    )

    lines.append(
        f"이에 따라 {top_names[0]}과 {top_names[1]} 비중 확대, "
        f"{bottom_name} 비중 축소를 추천합니다."
    )

    profile_name = {"conservative": "보수형", "moderate": "중립형", "aggressive": "공격형"}.get(risk_profile, risk_profile)
    lines.append(f"(현재 {profile_name} 기준)")

    return " ".join(lines)

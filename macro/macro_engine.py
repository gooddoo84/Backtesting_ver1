from __future__ import annotations

# Design Ref: S3.3 -- 4축 매크로 점수 + 국면 판별

import math

import numpy as np
import pandas as pd

from macro.config import (
    AXIS_NAMES,
    AXIS_WEIGHTS,
    MACRO_INDICATORS,
    PERCENTILE_LOOKBACK_YEARS,
    REGIME_CENTERS,
    REGIME_LABELS,
)
from macro.data_loader import get_demo_data, get_demo_percentiles, is_demo_mode


def transform_indicator(series: pd.Series, transform: str) -> pd.Series:
    """yoy, mom, level 변환."""
    if transform == "yoy":
        return series.pct_change(periods=12) * 100 if len(series) > 12 else series.pct_change() * 100
    if transform == "mom":
        return series.diff()
    return series  # level


def calculate_percentile(series: pd.Series, lookback_years: int = PERCENTILE_LOOKBACK_YEARS) -> float:
    """현재값의 과거 N년 대비 백분위 (0~100)."""
    if series is None or series.empty:
        return 50.0
    cutoff = series.index[-1] - pd.DateOffset(years=lookback_years)
    window = series[series.index >= cutoff]
    if window.empty:
        return 50.0
    current = window.iloc[-1]
    rank = (window < current).sum()
    return float(rank / len(window) * 100)


def calculate_trend(series: pd.Series | None, days: int) -> dict:
    """최근 N일 추세."""
    if series is None or len(series) < days + 1:
        return {"direction": "flat", "change": 0.0, "change_pct": 0.0}
    recent = series.iloc[-days:]
    start_val = recent.iloc[0]
    end_val = recent.iloc[-1]
    change = float(end_val - start_val)
    change_pct = float(change / abs(start_val) * 100) if start_val != 0 else 0.0
    if abs(change_pct) < 1.0:
        direction = "flat"
    elif change > 0:
        direction = "up"
    else:
        direction = "down"
    return {"direction": direction, "change": round(change, 2), "change_pct": round(change_pct, 1)}


def calculate_axis_scores(macro_data: dict[str, pd.Series | None]) -> dict[str, float]:
    """4축 점수 계산 (0~100)."""
    if is_demo_mode():
        demo_pct = get_demo_percentiles()
        scores = {}
        for axis, indicators in MACRO_INDICATORS.items():
            pcts = []
            for ind_id, meta in indicators.items():
                p = demo_pct.get(ind_id, 50.0)
                if meta.get("invert", False):
                    p = 100.0 - p
                pcts.append(p)
            scores[axis] = round(sum(pcts) / len(pcts), 1) if pcts else 50.0
        return scores

    scores: dict[str, float] = {}
    for axis, indicators in MACRO_INDICATORS.items():
        pcts: list[float] = []
        for ind_id, meta in indicators.items():
            series = macro_data.get(ind_id)
            if series is None:
                continue
            transformed = transform_indicator(series, meta["transform"])
            if transformed.empty:
                continue
            p = calculate_percentile(transformed)
            if meta.get("invert", False):
                p = 100.0 - p
            pcts.append(p)
        scores[axis] = round(sum(pcts) / len(pcts), 1) if pcts else 50.0
    return scores


def calculate_macro_score(axis_scores: dict[str, float]) -> float:
    """가중 평균 -> 0~100 최종 스코어."""
    total = 0.0
    weight_sum = 0.0
    for axis, weight in AXIS_WEIGHTS.items():
        if axis in axis_scores:
            total += axis_scores[axis] * weight
            weight_sum += weight
    if weight_sum == 0:
        return 50.0
    return round(total / weight_sum * 1.0, 1)


def _softmax_regime_probs(score: float) -> dict[str, float]:
    """각 국면 중앙값과의 거리를 softmax로 변환."""
    distances = {k: -((score - v) ** 2) / 200 for k, v in REGIME_CENTERS.items()}
    max_d = max(distances.values())
    exp_vals = {k: math.exp(v - max_d) for k, v in distances.items()}
    total = sum(exp_vals.values())
    return {k: round(v / total * 100, 1) for k, v in exp_vals.items()}


def determine_regime(
    macro_score: float,
    axis_scores: dict[str, float],
    macro_data: dict[str, pd.Series | None],
    trend_days: int,
) -> dict:
    """국면 판별. primary + 확률 + 드라이버."""
    probs = _softmax_regime_probs(macro_score)
    primary = max(probs, key=probs.get)

    # 핵심 드라이버 생성
    drivers = _generate_drivers(axis_scores, macro_data, trend_days)

    return {
        "primary": primary,
        "label": REGIME_LABELS.get(primary, primary),
        "probabilities": probs,
        "drivers": drivers,
    }


def _generate_drivers(
    axis_scores: dict[str, float],
    macro_data: dict[str, pd.Series | None],
    trend_days: int,
) -> list[str]:
    """국면 판단의 핵심 드라이버 3문장."""
    drivers: list[str] = []

    # 가장 높은/낮은 축
    sorted_axes = sorted(axis_scores.items(), key=lambda x: x[1], reverse=True)
    best_axis = sorted_axes[0]
    worst_axis = sorted_axes[-1]
    drivers.append(f"{AXIS_NAMES[best_axis[0]]} 점수가 {best_axis[1]:.0f}으로 가장 높음")
    drivers.append(f"{AXIS_NAMES[worst_axis[0]]} 점수가 {worst_axis[1]:.0f}으로 가장 낮음")

    # PMI 추세 판단
    pmi = macro_data.get("NAPM")
    if pmi is not None and not pmi.empty:
        trend = calculate_trend(pmi, trend_days)
        if trend["direction"] == "up":
            drivers.append(f"ISM PMI 최근 {trend['change']:+.1f}pt 상승 추세")
        elif trend["direction"] == "down":
            drivers.append(f"ISM PMI 최근 {trend['change']:+.1f}pt 하락 추세")
        else:
            drivers.append("ISM PMI 횡보 중")
    elif is_demo_mode():
        drivers.append("ISM PMI 52.1 — 확장 구간 유지 (데모)")

    return drivers[:3]


def interpret_macro_score(score: float) -> str:
    """점수 구간별 해석 문구."""
    if score < 25:
        return "침체 구간 -- 방어적 자산 배분이 유리한 환경입니다."
    if score < 50:
        return "바닥 형성 구간 -- 경기 둔화 속 회복 신호를 주시해야 합니다."
    if score < 75:
        return "초기 회복 구간 -- 성장 자산 비중 확대를 고려할 수 있습니다."
    return "확장/과열 구간 -- 과열 리스크에 주의하며 수익을 추구합니다."


def get_indicator_latest(macro_data: dict[str, pd.Series | None]) -> dict[str, float | None]:
    """각 지표의 최신값."""
    if is_demo_mode():
        demo = get_demo_data()
        return {k: v for k, v in demo.items()}

    result: dict[str, float | None] = {}
    for axis, indicators in MACRO_INDICATORS.items():
        for ind_id, meta in indicators.items():
            series = macro_data.get(ind_id)
            if series is not None and not series.empty:
                transformed = transform_indicator(series, meta["transform"])
                if not transformed.empty:
                    result[ind_id] = round(float(transformed.iloc[-1]), 2)
                else:
                    result[ind_id] = None
            else:
                result[ind_id] = None
    return result


def get_indicator_trends(
    macro_data: dict[str, pd.Series | None],
    trend_days: int,
) -> dict[str, dict]:
    """각 지표의 추세."""
    result: dict[str, dict] = {}
    for axis, indicators in MACRO_INDICATORS.items():
        for ind_id, meta in indicators.items():
            series = macro_data.get(ind_id)
            if series is not None:
                transformed = transform_indicator(series, meta["transform"])
                result[ind_id] = calculate_trend(transformed, trend_days)
            else:
                result[ind_id] = {"direction": "flat", "change": 0.0, "change_pct": 0.0}
    return result

from __future__ import annotations

# 4축 매크로 점수 + 국면 판별 (yfinance only, FRED 불필요)

import math

import pandas as pd

from macro.config import (
    AXIS_NAMES,
    AXIS_WEIGHTS,
    MACRO_INDICATORS,
    PERCENTILE_LOOKBACK_YEARS,
    REGIME_CENTERS,
    REGIME_LABELS,
)


def transform_indicator(series: pd.Series, transform: str) -> pd.Series:
    """yoy, mom, mom_pct, level 변환."""
    if series is None or series.empty:
        return pd.Series(dtype=float)
    if transform == "yoy":
        result = series.pct_change(periods=252) * 100  # 연간 (영업일)
        return result.dropna()
    if transform == "mom":
        return series.diff().dropna()
    if transform == "mom_pct":
        result = series.pct_change(periods=21) * 100  # 월간
        return result.dropna()
    return series  # level


def calculate_percentile(series: pd.Series, lookback_years: int = PERCENTILE_LOOKBACK_YEARS) -> float:
    """현재값의 과거 N년 대비 백분위 (0~100)."""
    if series is None or series.empty:
        return 50.0
    try:
        cutoff = series.index[-1] - pd.DateOffset(years=lookback_years)
        window = series[series.index >= cutoff]
        if len(window) < 2:
            return 50.0
        current = float(window.iloc[-1])
        rank = (window < current).sum()
        return float(rank / len(window) * 100)
    except Exception:
        return 50.0


def calculate_trend(series: pd.Series | None, days: int) -> dict:
    """최근 N일 추세."""
    if series is None or len(series) < max(days + 1, 2):
        return {"direction": "flat", "change": 0.0, "change_pct": 0.0}
    try:
        recent = series.iloc[-days:]
        start_val = float(recent.iloc[0])
        end_val = float(recent.iloc[-1])
        change = end_val - start_val
        change_pct = (change / abs(start_val) * 100) if start_val != 0 else 0.0
        if abs(change_pct) < 1.0:
            direction = "flat"
        elif change > 0:
            direction = "up"
        else:
            direction = "down"
        return {"direction": direction, "change": round(change, 2), "change_pct": round(change_pct, 1)}
    except Exception:
        return {"direction": "flat", "change": 0.0, "change_pct": 0.0}


def calculate_axis_scores(macro_data: dict[str, pd.Series | None]) -> dict[str, float]:
    """4축 점수 계산 (0~100)."""
    scores: dict[str, float] = {}
    for axis, indicators in MACRO_INDICATORS.items():
        pcts: list[float] = []
        for ind_id, meta in indicators.items():
            series = macro_data.get(ind_id)
            if series is None or (hasattr(series, 'empty') and series.empty):
                pcts.append(50.0)  # 데이터 없으면 중립
                continue
            transformed = transform_indicator(series, meta["transform"])
            if transformed.empty:
                pcts.append(50.0)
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
    return round(total / weight_sum, 1)


def _softmax_regime_probs(score: float) -> dict[str, float]:
    """각 국면 중앙값과의 거리를 softmax로 변환."""
    distances = {k: -((score - v) ** 2) / 200 for k, v in REGIME_CENTERS.items()}
    max_d = max(distances.values())
    exp_vals = {k: math.exp(v - max_d) for k, v in distances.items()}
    total = sum(exp_vals.values())
    if total == 0:
        return {k: 20.0 for k in REGIME_CENTERS}
    return {k: round(v / total * 100, 1) for k, v in exp_vals.items()}


def determine_regime(
    macro_score: float,
    axis_scores: dict[str, float],
    macro_data: dict[str, pd.Series | None],
    trend_days: int,
) -> dict:
    """국면 판별."""
    probs = _softmax_regime_probs(macro_score)
    primary = max(probs, key=lambda k: probs[k])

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
    """핵심 드라이버 3문장."""
    drivers: list[str] = []

    sorted_axes = sorted(axis_scores.items(), key=lambda x: x[1], reverse=True)
    if len(sorted_axes) >= 2:
        best = sorted_axes[0]
        worst = sorted_axes[-1]
        drivers.append(f"{AXIS_NAMES.get(best[0], best[0])} 점수 {best[1]:.0f} (가장 우호적)")
        drivers.append(f"{AXIS_NAMES.get(worst[0], worst[0])} 점수 {worst[1]:.0f} (가장 취약)")

    # VIX 추세
    vix = macro_data.get("VIX")
    if vix is not None and not vix.empty:
        trend = calculate_trend(vix, trend_days)
        if trend["direction"] == "up":
            drivers.append(f"VIX 최근 {trend['change_pct']:+.1f}% 상승 (리스크 증가)")
        elif trend["direction"] == "down":
            drivers.append(f"VIX 최근 {trend['change_pct']:+.1f}% 하락 (리스크 완화)")
        else:
            drivers.append("VIX 횡보 중")
    else:
        drivers.append("VIX 데이터 로딩 중")

    return drivers[:3]


def interpret_macro_score(score: float) -> str:
    """점수 구간별 해석."""
    if score < 25:
        return "침체 구간 -- 방어적 자산 배분이 유리한 환경"
    if score < 50:
        return "바닥 형성 구간 -- 경기 둔화 속 회복 신호 주시"
    if score < 75:
        return "초기 회복 구간 -- 성장 자산 비중 확대 고려"
    return "확장/과열 구간 -- 과열 리스크 주의"


def get_indicator_latest(macro_data: dict[str, pd.Series | None]) -> dict[str, float | None]:
    """각 지표의 최신값."""
    result: dict[str, float | None] = {}
    for axis, indicators in MACRO_INDICATORS.items():
        for ind_id, meta in indicators.items():
            series = macro_data.get(ind_id)
            if series is not None and not series.empty:
                try:
                    val = float(series.iloc[-1])
                    result[ind_id] = round(val, 2)
                except (IndexError, TypeError, ValueError):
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
        for ind_id, _meta in indicators.items():
            series = macro_data.get(ind_id)
            result[ind_id] = calculate_trend(series, trend_days)
    return result

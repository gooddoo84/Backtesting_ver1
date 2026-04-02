from __future__ import annotations

# Design Ref: S3.1 -- 거시지표/자산군/가중치 설정 상수

MACRO_INDICATORS: dict[str, dict] = {
    "liquidity": {
        "M2SL":  {"name": "미국 M2",        "fred_id": "M2SL",  "transform": "yoy", "invert": False},
        "WALCL": {"name": "Fed 대차대조표",  "fred_id": "WALCL", "transform": "yoy", "invert": False},
    },
    "real_economy": {
        "NAPM":   {"name": "ISM PMI",       "fred_id": "NAPM",   "transform": "level", "invert": False},
        "PAYEMS": {"name": "비농업 고용",    "fred_id": "PAYEMS", "transform": "mom",   "invert": False},
    },
    "rates": {
        "DFII10": {"name": "실질금리 10Y",   "fred_id": "DFII10", "transform": "level", "invert": True},
        "T10Y2Y": {"name": "수익률곡선 10Y-2Y","fred_id": "T10Y2Y","transform": "level", "invert": False},
    },
    "risk": {
        "BAMLC0A4CBBB": {"name": "BBB Credit Spread", "fred_id": "BAMLC0A4CBBB", "transform": "level", "invert": True},
        "VIX":           {"name": "VIX", "source": "yfinance", "ticker": "^VIX",  "transform": "level", "invert": True},
    },
}

AXIS_WEIGHTS: dict[str, float] = {
    "liquidity": 0.25,
    "real_economy": 0.30,
    "rates": 0.25,
    "risk": 0.20,
}

AXIS_NAMES: dict[str, str] = {
    "liquidity": "유동성",
    "real_economy": "실물경제",
    "rates": "금리",
    "risk": "리스크",
}

AXIS_COLORS: dict[str, str] = {
    "liquidity": "#38bdf8",
    "real_economy": "#34d399",
    "rates": "#fbbf24",
    "risk": "#f87171",
}

REGIME_CENTERS: dict[str, float] = {
    "Recession": 12.5,
    "Slowdown": 32.5,
    "Early Recovery": 50.0,
    "Expansion": 70.0,
    "Late Cycle": 90.0,
}

REGIME_LABELS: dict[str, str] = {
    "Recession": "침체 / 방어",
    "Slowdown": "둔화 / 바닥 형성",
    "Early Recovery": "초기 회복",
    "Expansion": "확장",
    "Late Cycle": "후기 사이클 / 과열",
}

REGIME_COLORS: dict[str, str] = {
    "Recession": "#f87171",
    "Slowdown": "#fbbf24",
    "Early Recovery": "#34d399",
    "Expansion": "#38bdf8",
    "Late Cycle": "#c084fc",
}

ASSETS: dict[str, dict] = {
    "kr_equity": {"name": "한국 주식",   "ticker": "069500.KS", "category": "growth"},
    "us_equity": {"name": "미국 주식",   "ticker": "SPY",       "category": "growth"},
    "bond":      {"name": "장기국채",    "ticker": "TLT",       "category": "defensive"},
    "gold":      {"name": "금",         "ticker": "GLD",       "category": "real_asset"},
    "cash":      {"name": "현금/단기채", "ticker": "SHV",       "category": "defensive"},
    "dollar":    {"name": "달러",       "ticker": "UUP",       "category": "defensive"},
}

ASSET_COLORS: dict[str, str] = {
    "kr_equity": "#38bdf8",
    "us_equity": "#7dd3fc",
    "bond":      "#fbbf24",
    "gold":      "#f59e0b",
    "cash":      "#9ca3af",
    "dollar":    "#34d399",
}

# 자산별 거시 감응도 [liquidity, real_economy, rates, risk]
ASSET_SENSITIVITY: dict[str, list[float]] = {
    "kr_equity": [+0.8, +0.9, +0.6, +0.7],
    "us_equity": [+0.7, +0.8, +0.7, +0.6],
    "bond":      [+0.3, -0.5, +0.9, +0.4],
    "gold":      [+0.6, -0.2, +0.8, +0.3],
    "cash":      [-0.3, -0.4, -0.2, +0.8],
    "dollar":    [-0.5, +0.2, -0.7, +0.5],
}

RISK_PROFILES: dict[str, dict[str, float]] = {
    "conservative": {"growth": 0.7, "defensive": 1.5, "real_asset": 0.9},
    "moderate":     {"growth": 1.0, "defensive": 1.0, "real_asset": 1.0},
    "aggressive":   {"growth": 1.5, "defensive": 0.5, "real_asset": 1.1},
}

RISK_PROFILE_NAMES: dict[str, str] = {
    "conservative": "보수형",
    "moderate": "중립형",
    "aggressive": "공격형",
}

PERCENTILE_LOOKBACK_YEARS: int = 10

TREND_PERIODS: dict[str, int] = {
    "1주": 5,
    "1개월": 21,
    "1분기": 63,
}

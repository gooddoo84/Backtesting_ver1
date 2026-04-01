from __future__ import annotations

# Design Ref: §4.1 — ETF 목록, 전략 설명, 기본값 상수 관리

# ETF 목록 (ticker → 한글명)
ETF_LIST: dict[str, str] = {
    "069500.KS": "KODEX 200",
    "102110.KS": "TIGER 200",
    "148020.KS": "KBSTAR 200",
    "226490.KS": "KODEX 코스피",
    "114800.KS": "KODEX 인버스",
}

# S&P 500 벤치마크
BENCHMARK_TICKER: str = "^GSPC"
BENCHMARK_NAME: str = "S&P 500"

# 기본값
DEFAULT_INVESTMENT: int = 100_000        # 회당 투자금 (원)
DEFAULT_YEARS: int = 10                   # 기본 투자 기간 (년)
DEFAULT_DIP_THRESHOLD: float = -0.05     # Dip Buying 하락 임계값
DEFAULT_MA_SHORT: int = 50               # Momentum 단기 이동평균
DEFAULT_MA_LONG: int = 200               # Momentum 장기 이동평균

# 돌파 추세추종 기본값
DEFAULT_BREAKOUT_DONCHIAN: int = 20      # Donchian 채널 기간
DEFAULT_BREAKOUT_ATR: int = 14           # ATR 기간
DEFAULT_BREAKOUT_VOL_MULT: float = 1.5   # 거래량 배수

# 돈치안 추세추종 기본값
DEFAULT_DC_PERIOD: int = 18              # Donchian 채널 기간
DEFAULT_DC_MA_FAST: int = 5              # 단기 이동평균
DEFAULT_DC_MA_SLOW: int = 20             # 장기 이동평균
DEFAULT_DC_RR_RATIO: float = 2.0         # 손익비

# 전략 설명 매핑 (UI 표시용)
STRATEGY_DESCRIPTIONS: dict[str, str] = {
    "dca_weekly": "가격과 상관없이 매주 월요일에 같은 금액을 투자하는 방식입니다.",
    "dca_monthly": "매달 마지막 거래일에 정해진 금액을 투자하는 방식입니다.",
    "lump_sum": "매년 첫 거래일에 1년치 투자금을 한 번에 투자하는 방식입니다.",
    "dip_buying": "시장이 최근 고점 대비 일정 수준(기본 -5%) 하락했을 때 매수하는 전략입니다.",
    "momentum": "주가가 이동평균선(기본 50일) 위에 있을 때만 매수하는 추세 추종 전략입니다.",
    "value_avg": "포트폴리오 목표 가치를 설정하고, 부족분만큼 매수하여 성장 속도를 조절하는 전략입니다.",
    "breakout_trend": "20일 Donchian 채널 상단 돌파 + 거래량 1.5배 + VWAP 위 마감 시 진입. 손절: 진입가-1ATR. 익절: +2R 50%청산, +3R 트레일링.",
    "donchian_trend": "Donchian 채널 + 이동평균 추세추종. 20MA 상승 시 5MA 아래에서 매수, 하락 시 5MA 위에서 매도(인버스). 손익비 2:1.",
}

# 전략 카드 UI 메타데이터
STRATEGY_META: dict[str, dict] = {
    "dca_weekly": {
        "icon": "📅",
        "short": "매주 정액 투자",
        "category": "적립식",
        "risk": "낮음",
    },
    "dca_monthly": {
        "icon": "🗓️",
        "short": "매월 정액 투자",
        "category": "적립식",
        "risk": "낮음",
    },
    "lump_sum": {
        "icon": "💰",
        "short": "연초 일시 투자",
        "category": "적립식",
        "risk": "중간",
    },
    "dip_buying": {
        "icon": "📉",
        "short": "하락 시 저점 매수",
        "category": "타이밍",
        "risk": "중간",
    },
    "momentum": {
        "icon": "🚀",
        "short": "추세 추종 매수",
        "category": "타이밍",
        "risk": "중간",
    },
    "value_avg": {
        "icon": "⚖️",
        "short": "가치 평균 투자",
        "category": "적립식",
        "risk": "낮음",
    },
    "breakout_trend": {
        "icon": "⚡",
        "short": "채널 돌파 매매",
        "category": "액티브",
        "risk": "높음",
    },
    "donchian_trend": {
        "icon": "🔥",
        "short": "돈치안 추세 매매",
        "category": "액티브",
        "risk": "높음",
    },
}

# 카테고리 표시 순서
STRATEGY_CATEGORIES: list[tuple[str, str]] = [
    ("적립식", "정기적으로 일정 금액을 투자"),
    ("타이밍", "시장 상황에 따라 투자 시점 결정"),
    ("액티브", "적극적 매매로 수익 추구"),
]

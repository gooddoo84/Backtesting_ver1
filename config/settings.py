from __future__ import annotations

# Design Ref: §4.1 — ETF 목록, 전략 설명, 기본값 상수 관리

# ETF 목록 (ticker → 한글명)
ETF_LIST: dict[str, str] = {
    "069500.KS": "KODEX 200",
    "102110.KS": "TIGER 200",
    "148020.KS": "KBSTAR 200",
    "226490.KS": "KODEX 코스피",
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

# 전략 설명 매핑 (UI 표시용)
STRATEGY_DESCRIPTIONS: dict[str, str] = {
    "dca_weekly": "가격과 상관없이 매주 월요일에 같은 금액을 투자하는 방식입니다.",
    "dca_monthly": "매달 마지막 거래일에 정해진 금액을 투자하는 방식입니다.",
    "lump_sum": "매년 첫 거래일에 1년치 투자금을 한 번에 투자하는 방식입니다.",
    "dip_buying": "시장이 최근 고점 대비 일정 수준(기본 -5%) 하락했을 때 매수하는 전략입니다.",
    "momentum": "주가가 이동평균선(기본 50일) 위에 있을 때만 매수하는 추세 추종 전략입니다.",
    "value_avg": "포트폴리오 목표 가치를 설정하고, 부족분만큼 매수하여 성장 속도를 조절하는 전략입니다.",
}

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PresetCombo:
    """주식+채권 프리셋 조합 정의."""
    name: str
    stock_ticker: str
    stock_name: str
    bond_ticker: str
    bond_name: str
    market: str        # "US" | "KR"
    currency: str      # "USD" | "KRW"


PRESET_COMBOS: list[PresetCombo] = [
    PresetCombo(
        name="US 전체시장 + 장기채 (VTI+TLT)",
        stock_ticker="VTI", stock_name="VTI",
        bond_ticker="TLT", bond_name="TLT",
        market="US", currency="USD",
    ),
    PresetCombo(
        name="US S&P500 + 장기채 (VOO+TLT)",
        stock_ticker="VOO", stock_name="VOO",
        bond_ticker="TLT", bond_name="TLT",
        market="US", currency="USD",
    ),
    PresetCombo(
        name="US 나스닥 + 장기채 (QQQ+TLT)",
        stock_ticker="QQQ", stock_name="QQQ",
        bond_ticker="TLT", bond_name="TLT",
        market="US", currency="USD",
    ),
    PresetCombo(
        name="KR 코스피 + 국고채 (KODEX200+국고채10년)",
        stock_ticker="069500.KS", stock_name="KODEX 200",
        bond_ticker="152380.KS", bond_name="KODEX 국고채10년",
        market="KR", currency="KRW",
    ),
    PresetCombo(
        name="KR 미국S&P + 미국채 (TIGER S&P500+미국채10년)",
        stock_ticker="360750.KS", stock_name="TIGER 미국S&P500",
        bond_ticker="305080.KS", bond_name="TIGER 미국채10년선물",
        market="KR", currency="KRW",
    ),
]

# 프리셋 이름 → PresetCombo 매핑
PRESET_MAP: dict[str, PresetCombo] = {p.name: p for p in PRESET_COMBOS}

# 수수료 기본값
DEFAULT_FEE_KR_BUY: float = 0.00015       # 국내 ETF 매수 0.015%
DEFAULT_FEE_KR_SELL: float = 0.00015       # 국내 ETF 매도 0.015%
DEFAULT_FEE_US_BUY: float = 0.0007         # 미국 ETF 매수 0.07%
DEFAULT_FEE_US_SELL: float = 0.0007         # 미국 ETF 매도 0.07%
DEFAULT_FX_SPREAD: float = 0.002            # 원↔달러 환전 스프레드 0.2%

# 백테스트 기본값
DEFAULT_INITIAL_KRW: int = 100_000_000     # 1억원
DEFAULT_TARGET_WEIGHT: float = 0.50         # 50:50
DEFAULT_REBAL_THRESHOLD: float = 0.05       # 5%p

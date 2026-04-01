# Design Ref: §4.11 — 한국식 숫자 포맷팅 유틸리티


def format_krw(amount: float) -> str:
    """한국 원화 포맷: 1234567 → '1,234,567원'"""
    return f"{amount:,.0f}원"


def format_percent(value: float, decimals: int = 2) -> str:
    """퍼센트 포맷: 12.345 → '12.35%'"""
    return f"{value:,.{decimals}f}%"


def format_number(value: float, decimals: int = 0) -> str:
    """숫자 포맷: 1234.5 → '1,235'"""
    return f"{value:,.{decimals}f}"

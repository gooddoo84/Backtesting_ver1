from __future__ import annotations

# Design Ref: §3.1 — Strategy 추상 클래스 + TradeSignal 정의
# Plan SC: 모든 전략이 Strategy 추상 클래스를 상속하여 일관된 인터페이스 제공

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from enum import Enum

import pandas as pd


class TradeAction(Enum):
    """매매 방향"""
    BUY = "buy"
    SELL = "sell"
    SHORT_ENTRY = "short_entry"   # 숏 진입 (하방 베팅)
    SHORT_EXIT = "short_exit"     # 숏 청산


@dataclass
class TradeSignal:
    """매매 신호"""
    date: date              # 매매일
    amount: float           # 투자금액 (원), SELL 시 청산 비율 (0.0~1.0)
    action: TradeAction = TradeAction.BUY  # 기본값 BUY (기존 전략 호환)


class Strategy(ABC):
    """투자 전략 추상 클래스. 모든 전략은 이 클래스를 상속한다."""

    name: str               # 전략 이름 (한글)
    strategy_id: str        # 전략 ID (영문)
    description: str        # 설명 (UI 표시용)

    @abstractmethod
    def generate_signals(
        self,
        prices: pd.DataFrame,
        investment_amount: float,
        trading_days: pd.DatetimeIndex,
        **params,
    ) -> list[TradeSignal]:
        """
        매수 신호 목록을 생성한다.

        Args:
            prices: 가격 데이터 (Close 컬럼 포함)
            investment_amount: 회당 투자금액 (원)
            trading_days: 실제 거래일 인덱스
            **params: 전략별 추가 파라미터

        Returns:
            매수 신호 리스트
        """
        ...

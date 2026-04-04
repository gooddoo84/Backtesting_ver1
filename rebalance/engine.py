from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

from data.loader import load_price_data, get_trading_days
from utils.trading_days import get_weekly_trading_days
from rebalance.config import (
    DEFAULT_FEE_KR_BUY, DEFAULT_FEE_KR_SELL,
    DEFAULT_FEE_US_BUY, DEFAULT_FEE_US_SELL,
    DEFAULT_FX_SPREAD, DEFAULT_INITIAL_KRW,
    DEFAULT_REBAL_THRESHOLD, DEFAULT_TARGET_WEIGHT,
    PresetCombo,
)
from rebalance.fx import load_fx_data, get_fx_rate, convert_krw_to_usd
from rebalance.portfolio import (
    AssetPosition, DailySnapshot, RebalanceLog, RebalancePortfolio,
    RebalanceResult, WeightLog,
)


@dataclass
class FeeSettings:
    """수수료 설정."""
    kr_buy: float = DEFAULT_FEE_KR_BUY
    kr_sell: float = DEFAULT_FEE_KR_SELL
    us_buy: float = DEFAULT_FEE_US_BUY
    us_sell: float = DEFAULT_FEE_US_SELL
    fx_spread: float = DEFAULT_FX_SPREAD

    def buy_rate(self, market: str) -> float:
        return self.us_buy if market == "US" else self.kr_buy

    def sell_rate(self, market: str) -> float:
        return self.us_sell if market == "US" else self.kr_sell


def run_rebalance_backtest(
    preset: PresetCombo,
    start_date: date,
    end_date: date,
    threshold: float = DEFAULT_REBAL_THRESHOLD,
    fees: FeeSettings | None = None,
    initial_krw: int = DEFAULT_INITIAL_KRW,
) -> RebalanceResult:
    """
    2자산 포트폴리오 리밸런싱 백테스트를 실행한다.

    흐름:
    1. 주식·채권 가격 데이터 로드
    2. 미국 조합이면 환율 로드 + 초기 투자금 USD 환전
    3. 초기 50:50 매수
    4. 매주 목요일: 비중 체크 → 임계값 초과 시 리밸런싱
    5. 일별 스냅샷 기록
    6. 결과 집계
    """
    if fees is None:
        fees = FeeSettings()

    is_us = preset.market == "US"

    # ── 데이터 로드 ──
    stock_prices = load_price_data(preset.stock_ticker, start_date, end_date)
    bond_prices = load_price_data(preset.bond_ticker, start_date, end_date)

    # 두 자산의 공통 거래일만 사용
    common_dates = stock_prices.index.intersection(bond_prices.index)
    if len(common_dates) == 0:
        raise ValueError("주식과 채권의 공통 거래일이 없습니다.")

    stock_close = stock_prices.loc[common_dates, "Close"].squeeze()
    bond_close = bond_prices.loc[common_dates, "Close"].squeeze()
    trading_days = pd.DatetimeIndex(common_dates)

    # 환율 데이터 (미국 조합만)
    fx_series: pd.Series | None = None
    if is_us:
        fx_series = load_fx_data(start_date, end_date)

    # ── 매주 목요일 매수일 ──
    thursday_days = get_weekly_trading_days(trading_days, weekday=3)

    # ── 포트폴리오 초기화 ──
    assets = [
        AssetPosition(ticker=preset.stock_ticker, name=preset.stock_name),
        AssetPosition(ticker=preset.bond_ticker, name=preset.bond_name),
    ]
    portfolio = RebalancePortfolio(assets, currency=preset.currency)

    result = RebalanceResult(
        preset_name=preset.name,
        market=preset.market,
        currency=preset.currency,
        initial_krw=initial_krw,
    )

    # ── 초기 투자 ──
    first_date = trading_days[0].date()
    initial_fx_rate = 1.0
    initial_fx_cost = 0.0

    if is_us:
        initial_fx_rate = get_fx_rate(fx_series, first_date)
        usd_amount, fx_cost = convert_krw_to_usd(initial_krw, initial_fx_rate, fees.fx_spread)
        initial_fx_cost = fx_cost
        portfolio.cumul_fx_cost = fx_cost
        invest_amount = usd_amount
    else:
        invest_amount = float(initial_krw)

    result.initial_fx_rate = initial_fx_rate
    result.initial_fx_cost = initial_fx_cost
    result.initial_usd = invest_amount if is_us else 0.0

    # 50:50 초기 매수
    half = invest_amount / 2.0
    stock_price_0 = float(stock_close.iloc[0])
    bond_price_0 = float(bond_close.iloc[0])

    portfolio.buy(0, stock_price_0, half, fees.buy_rate(preset.market))
    portfolio.buy(1, bond_price_0, half, fees.buy_rate(preset.market))

    # ── 상태 추적 변수 ──
    prev_weight_int: int | None = None  # 이전 정수% 비중 (주식 기준)
    rebal_dates: set[date] = set()
    weight_logs: list[WeightLog] = []
    rebal_logs: list[RebalanceLog] = []
    snapshots: list[DailySnapshot] = []

    thursday_set = set(thursday_days)

    # ── 일별 루프 ──
    for dt in trading_days:
        d = dt.date()
        sp = float(stock_close.loc[dt])
        bp = float(bond_close.loc[dt])
        prices = [sp, bp]
        fx_rate = get_fx_rate(fx_series, d) if is_us else 1.0

        is_thursday = dt in thursday_set
        rebalanced = False

        # 목요일: 비중 체크 + 리밸런싱
        if is_thursday and d != first_date:
            weights = portfolio.get_weights(prices)
            stock_w = weights[0]
            deviation = abs(stock_w - DEFAULT_TARGET_WEIGHT)

            if deviation >= threshold:
                rebal_log = _execute_rebalance(
                    portfolio, prices, fees, preset.market, is_us,
                )
                rebal_log.date = d
                rebal_logs.append(rebal_log)
                rebalanced = True
                rebal_dates.add(d)

        # 스냅샷 기록
        values = portfolio.get_values(prices)
        total_val = portfolio.get_total_value(prices)
        weights = portfolio.get_weights(prices)

        if is_us:
            total_krw = total_val * fx_rate
            total_usd = total_val
        else:
            total_krw = total_val
            total_usd = 0.0

        cumul_ret = (total_krw - initial_krw) / initial_krw * 100 if initial_krw > 0 else 0.0
        cumul_ret_usd = 0.0
        if is_us and result.initial_usd > 0:
            cumul_ret_usd = (total_usd - result.initial_usd) / result.initial_usd * 100

        snap = DailySnapshot(
            date=d,
            stock_value=values[0],
            bond_value=values[1],
            cash=portfolio.cash,
            total_value=total_val,
            total_value_krw=total_krw,
            stock_weight=weights[0],
            bond_weight=weights[1],
            fx_rate=fx_rate,
            stock_shares=portfolio.assets[0].shares,
            bond_shares=portfolio.assets[1].shares,
            cumul_fee=portfolio.cumul_fee,
            cumul_fx_cost=portfolio.cumul_fx_cost,
            rebalanced=rebalanced,
            cumul_return_pct=cumul_ret,
            total_value_usd=total_usd,
            cumul_return_usd_pct=cumul_ret_usd,
        )
        snapshots.append(snap)

        # 비중 변동 로그 (정수% 단위 변동 시)
        cur_weight_int = round(weights[0] * 100)
        if prev_weight_int is None or cur_weight_int != prev_weight_int:
            weight_logs.append(WeightLog(
                date=d,
                stock_value=values[0],
                bond_value=values[1],
                total_value=total_val,
                stock_weight_pct=cur_weight_int,
                bond_weight_pct=100 - cur_weight_int,
                fx_rate=fx_rate,
                stock_shares=portfolio.assets[0].shares,
                bond_shares=portfolio.assets[1].shares,
                cash=portfolio.cash,
                cumul_fee=portfolio.cumul_fee,
                cumul_fx_cost=portfolio.cumul_fx_cost,
            ))
            prev_weight_int = cur_weight_int

    # ── 결과 집계 ──
    result.snapshots = snapshots
    result.weight_logs = weight_logs
    result.rebalance_logs = rebal_logs
    result.rebalance_count = len(rebal_logs)

    if snapshots:
        last = snapshots[-1]
        result.final_value_krw = last.total_value_krw
        result.total_return_pct = last.cumul_return_pct
        result.total_fee = portfolio.cumul_fee
        result.total_fx_cost_krw = portfolio.cumul_fx_cost

        # 수수료 KRW 환산
        if is_us and last.fx_rate > 0:
            result.total_fee_krw = portfolio.cumul_fee * last.fx_rate
        else:
            result.total_fee_krw = portfolio.cumul_fee

        # CAGR / MDD (원화 기준)
        days = (snapshots[-1].date - snapshots[0].date).days
        years = days / 365.25 if days > 0 else 0
        if years > 0 and initial_krw > 0 and result.final_value_krw > 0:
            result.cagr_pct = ((result.final_value_krw / initial_krw) ** (1 / years) - 1) * 100

        result.mdd_pct = _calculate_mdd([s.total_value_krw for s in snapshots])

        # USD 기준 (미국 조합)
        if is_us:
            result.final_value_usd = last.total_value_usd
            result.total_return_usd_pct = last.cumul_return_usd_pct
            if years > 0 and result.initial_usd > 0 and result.final_value_usd > 0:
                result.cagr_usd_pct = (
                    (result.final_value_usd / result.initial_usd) ** (1 / years) - 1
                ) * 100
            result.mdd_usd_pct = _calculate_mdd([s.total_value_usd for s in snapshots])

            # 환율 효과 = 원화 수익 - 달러 수익(원화 환산)
            usd_return_krw = (result.final_value_usd - result.initial_usd) * last.fx_rate
            krw_return = result.final_value_krw - initial_krw
            result.fx_effect_krw = krw_return - usd_return_krw

    return result


def _execute_rebalance(
    portfolio: RebalancePortfolio,
    prices: list[float],
    fees: FeeSettings,
    market: str,
    is_us: bool,
) -> RebalanceLog:
    """리밸런싱을 실행한다. 비중 초과 자산 매도 → 부족 자산 매수."""
    weights_before = portfolio.get_weights(prices)
    total_val = portfolio.get_total_value(prices)
    target_each = (total_val - portfolio.cash) * DEFAULT_TARGET_WEIGHT

    values = portfolio.get_values(prices)
    fee_before = portfolio.cumul_fee

    # 어떤 자산이 초과인지 판별
    if values[0] > values[1]:
        over_idx, under_idx = 0, 1
    else:
        over_idx, under_idx = 1, 0

    over_excess = values[over_idx] - target_each
    sell_rate = fees.sell_rate(market)
    buy_rate = fees.buy_rate(market)

    # 매도: 초과 자산
    sell_shares = over_excess / prices[over_idx]
    sell_proceeds = portfolio.sell(over_idx, prices[over_idx], sell_shares, sell_rate)
    portfolio.cash += sell_proceeds

    # 매수: 부족 자산 (매도 대금으로)
    buy_shares = portfolio.buy(under_idx, prices[under_idx], sell_proceeds, buy_rate)
    portfolio.cash -= sell_proceeds  # buy에서 사용했으므로 차감

    weights_after = portfolio.get_weights(prices)
    fee_this = portfolio.cumul_fee - fee_before

    fx_note = "달러 내 재배분" if is_us else "원화 내 재배분"

    return RebalanceLog(
        date=None,  # caller가 설정
        weight_before=(weights_before[0] * 100, weights_before[1] * 100),
        weight_after=(weights_after[0] * 100, weights_after[1] * 100),
        sell_asset=portfolio.assets[over_idx].name,
        sell_shares=sell_shares,
        sell_amount=over_excess,
        buy_asset=portfolio.assets[under_idx].name,
        buy_shares=buy_shares,
        buy_amount=sell_proceeds,
        fee=fee_this,
        fx_note=fx_note,
    )


def _calculate_mdd(values: list[float]) -> float:
    """값 리스트에서 최대 낙폭(%)을 계산한다."""
    if not values:
        return 0.0
    peak = 0.0
    max_dd = 0.0
    for v in values:
        if v > peak:
            peak = v
        if peak > 0:
            dd = (peak - v) / peak * 100
            if dd > max_dd:
                max_dd = dd
    return max_dd


def build_daily_dataframe(result: RebalanceResult) -> pd.DataFrame:
    """결과 스냅샷을 DataFrame으로 변환한다 (FR-10)."""
    rows = []
    for s in result.snapshots:
        row = {
            "날짜": s.date,
            "주식 평가금액": round(s.stock_value, 2),
            "채권 평가금액": round(s.bond_value, 2),
            "현금": round(s.cash, 2),
            "총 평가금액": round(s.total_value, 2),
            "총 평가금액(KRW)": round(s.total_value_krw, 0),
            "주식 비중(%)": round(s.stock_weight * 100, 1),
            "채권 비중(%)": round(s.bond_weight * 100, 1),
            "환율(USD/KRW)": round(s.fx_rate, 2),
            "주식 수량": round(s.stock_shares, 4),
            "채권 수량": round(s.bond_shares, 4),
            "누적 수수료": round(s.cumul_fee, 2),
            "누적 환전비용(KRW)": round(s.cumul_fx_cost, 0),
            "누적 수익률(%)": round(s.cumul_return_pct, 2),
            "리밸런싱": "Y" if s.rebalanced else "",
        }
        if result.market == "US":
            row["총 평가금액(USD)"] = round(s.total_value_usd, 2)
            row["누적 수익률_USD(%)"] = round(s.cumul_return_usd_pct, 2)
        rows.append(row)

    return pd.DataFrame(rows)

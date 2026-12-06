"""Bond pricing engine: dirty/clean price, yield-to-maturity, duration, convexity."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from scipy.optimize import brentq

from src.cash_flow import CashFlow, Frequency, generate_schedule
from src.day_count import DayCountConvention, day_count_fraction


@dataclass(frozen=True, slots=True)
class BondSpec:
    face_value: float
    coupon_rate: float
    maturity: date
    settlement: date
    frequency: Frequency
    day_count: DayCountConvention


@dataclass(frozen=True, slots=True)
class PricingResult:
    dirty_price: float
    clean_price: float
    accrued_interest: float
    ytm: float
    macaulay_duration: float
    modified_duration: float
    convexity: float
    dv01: float
    cash_flows: list[CashFlow]


def _pv_cash_flows(flows: list[CashFlow], ytm: float, freq: int) -> float:
    """Present value of cash flows given a yield."""
    pv = 0.0
    cumulative_dcf = 0.0
    for cf in flows:
        cumulative_dcf += cf.dcf
        if freq == 0:
            discount = 1.0 / (1.0 + ytm * cumulative_dcf) if ytm * cumulative_dcf > -1 else float("inf")
        else:
            periods = cumulative_dcf * freq
            discount = (1.0 + ytm / freq) ** (-periods)
        pv += cf.total * discount
    return pv


def _accrued_interest(
    settlement: date,
    maturity: date,
    coupon_rate: float,
    face_value: float,
    frequency: Frequency,
    day_count: DayCountConvention,
) -> float:
    if frequency == Frequency.ZERO_COUPON:
        return 0.0

    months_per_period = 12 // frequency.value
    from dateutil.relativedelta import relativedelta

    # find the last coupon date before settlement
    dt = maturity
    while dt > settlement:
        dt = dt - relativedelta(months=months_per_period)
    last_coupon = dt
    next_coupon = last_coupon + relativedelta(months=months_per_period)

    accrual_dcf = day_count_fraction(last_coupon, settlement, day_count)
    period_dcf = day_count_fraction(last_coupon, next_coupon, day_count)

    coupon_per_period = face_value * coupon_rate / frequency.value
    return coupon_per_period * (accrual_dcf / period_dcf)


def price_bond(spec: BondSpec, ytm: float) -> float:
    flows = generate_schedule(
        spec.settlement, spec.maturity, spec.coupon_rate,
        spec.face_value, spec.frequency, spec.day_count,
    )
    return _pv_cash_flows(flows, ytm, spec.frequency.value)


def compute_ytm(spec: BondSpec, market_price: float) -> float:
    flows = generate_schedule(
        spec.settlement, spec.maturity, spec.coupon_rate,
        spec.face_value, spec.frequency, spec.day_count,
    )
    freq = spec.frequency.value

    def objective(y: float) -> float:
        return _pv_cash_flows(flows, y, freq) - market_price

    return brentq(objective, -0.5, 10.0, xtol=1e-12, maxiter=1000)


def full_pricing(spec: BondSpec, market_price: float | None = None, ytm: float | None = None) -> PricingResult:
    if market_price is None and ytm is None:
        raise ValueError("Provide either market_price or ytm")

    flows = generate_schedule(
        spec.settlement, spec.maturity, spec.coupon_rate,
        spec.face_value, spec.frequency, spec.day_count,
    )
    freq = spec.frequency.value

    if ytm is None:
        ytm = compute_ytm(spec, market_price)

    dirty = _pv_cash_flows(flows, ytm, freq)

    ai = _accrued_interest(
        spec.settlement, spec.maturity, spec.coupon_rate,
        spec.face_value, spec.frequency, spec.day_count,
    )
    clean = dirty - ai

    # Macaulay duration
    mac_dur = 0.0
    cumulative_dcf = 0.0
    for cf in flows:
        cumulative_dcf += cf.dcf
        if freq == 0:
            discount = 1.0 / (1.0 + ytm * cumulative_dcf)
        else:
            periods = cumulative_dcf * freq
            discount = (1.0 + ytm / freq) ** (-periods)
        mac_dur += cumulative_dcf * cf.total * discount
    mac_dur /= dirty

    # Modified duration
    if freq == 0:
        mod_dur = mac_dur / (1.0 + ytm * mac_dur)
    else:
        mod_dur = mac_dur / (1.0 + ytm / freq)

    # Convexity
    convexity = 0.0
    cumulative_dcf = 0.0
    for cf in flows:
        cumulative_dcf += cf.dcf
        if freq == 0:
            t = cumulative_dcf
            discount = 1.0 / (1.0 + ytm * t)
            convexity += cf.total * discount * t * (t + 1.0 / (1.0 + ytm * t))
        else:
            periods = cumulative_dcf * freq
            discount = (1.0 + ytm / freq) ** (-periods)
            convexity += cf.total * discount * periods * (periods + 1)
    if freq == 0:
        convexity /= dirty
    else:
        convexity /= dirty * freq * freq

    # DV01: dollar value of 1 basis point
    bp = 0.0001
    price_up = _pv_cash_flows(flows, ytm - bp, freq)
    price_down = _pv_cash_flows(flows, ytm + bp, freq)
    dv01 = (price_up - price_down) / 2.0

    return PricingResult(
        dirty_price=round(dirty, 8),
        clean_price=round(clean, 8),
        accrued_interest=round(ai, 8),
        ytm=round(ytm, 10),
        macaulay_duration=round(mac_dur, 8),
        modified_duration=round(mod_dur, 8),
        convexity=round(convexity, 8),
        dv01=round(dv01, 8),
        cash_flows=flows,
    )

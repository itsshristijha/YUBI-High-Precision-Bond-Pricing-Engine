"""Cash-flow schedule generation for fixed-income instruments."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum

from dateutil.relativedelta import relativedelta

from src.day_count import DayCountConvention, day_count_fraction


class Frequency(int, Enum):
    ANNUAL = 1
    SEMI_ANNUAL = 2
    QUARTERLY = 4
    MONTHLY = 12
    ZERO_COUPON = 0


@dataclass(frozen=True, slots=True)
class CashFlow:
    date: date
    coupon: float
    principal: float
    dcf: float  # day-count fraction from previous date

    @property
    def total(self) -> float:
        return self.coupon + self.principal


def generate_schedule(
    settlement: date,
    maturity: date,
    coupon_rate: float,
    face_value: float,
    frequency: Frequency,
    day_count: DayCountConvention,
) -> list[CashFlow]:
    if settlement >= maturity:
        raise ValueError("Settlement must be before maturity")
    if face_value <= 0:
        raise ValueError("Face value must be positive")
    if coupon_rate < 0:
        raise ValueError("Coupon rate cannot be negative")

    if frequency == Frequency.ZERO_COUPON:
        dcf = day_count_fraction(settlement, maturity, day_count)
        return [CashFlow(date=maturity, coupon=0.0, principal=face_value, dcf=dcf)]

    months_per_period = 12 // frequency.value
    coupon_per_period = face_value * coupon_rate / frequency.value

    dates: list[date] = []
    dt = maturity
    while dt > settlement:
        dates.append(dt)
        dt = dt - relativedelta(months=months_per_period)
    dates.sort()

    flows: list[CashFlow] = []
    prev = settlement
    for i, cf_date in enumerate(dates):
        dcf = day_count_fraction(prev, cf_date, day_count)
        is_last = i == len(dates) - 1
        flows.append(
            CashFlow(
                date=cf_date,
                coupon=coupon_per_period,
                principal=face_value if is_last else 0.0,
                dcf=dcf,
            )
        )
        prev = cf_date

    return flows

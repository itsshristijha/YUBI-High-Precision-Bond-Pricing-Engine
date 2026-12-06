"""Day-count fraction conventions per ISDA / ICMA standards."""

from __future__ import annotations

import calendar
from datetime import date
from enum import Enum


class DayCountConvention(str, Enum):
    ACT_360 = "ACT/360"
    ACT_365 = "ACT/365"
    ACT_ACT = "ACT/ACT"
    THIRTY_360 = "30/360"
    THIRTY_360_E = "30E/360"


def _is_leap(year: int) -> bool:
    return calendar.isleap(year)


def actual_days(d1: date, d2: date) -> int:
    return (d2 - d1).days


def day_count_fraction(d1: date, d2: date, convention: DayCountConvention) -> float:
    if d1 > d2:
        raise ValueError(f"Start date {d1} must be before end date {d2}")
    if d1 == d2:
        return 0.0

    if convention == DayCountConvention.ACT_360:
        return actual_days(d1, d2) / 360.0

    if convention == DayCountConvention.ACT_365:
        return actual_days(d1, d2) / 365.0

    if convention == DayCountConvention.ACT_ACT:
        return _act_act_isda(d1, d2)

    if convention == DayCountConvention.THIRTY_360:
        return _thirty_360(d1, d2)

    if convention == DayCountConvention.THIRTY_360_E:
        return _thirty_360_european(d1, d2)

    raise ValueError(f"Unknown convention: {convention}")


def _act_act_isda(d1: date, d2: date) -> float:
    if d1.year == d2.year:
        days_in_year = 366.0 if _is_leap(d1.year) else 365.0
        return actual_days(d1, d2) / days_in_year

    fraction = 0.0
    year_start_of_next = date(d1.year + 1, 1, 1)
    days_in_first_year = 366.0 if _is_leap(d1.year) else 365.0
    fraction += actual_days(d1, year_start_of_next) / days_in_first_year

    for y in range(d1.year + 1, d2.year):
        fraction += 1.0

    if d2.year > d1.year:
        year_start = date(d2.year, 1, 1)
        days_in_last_year = 366.0 if _is_leap(d2.year) else 365.0
        fraction += actual_days(year_start, d2) / days_in_last_year

    return fraction


def _thirty_360(d1: date, d2: date) -> float:
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day

    if dd1 == 31:
        dd1 = 30
    if dd2 == 31 and dd1 >= 30:
        dd2 = 30

    return (360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)) / 360.0


def _thirty_360_european(d1: date, d2: date) -> float:
    y1, m1, dd1 = d1.year, d1.month, d1.day
    y2, m2, dd2 = d2.year, d2.month, d2.day

    if dd1 == 31:
        dd1 = 30
    if dd2 == 31:
        dd2 = 30

    return (360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)) / 360.0

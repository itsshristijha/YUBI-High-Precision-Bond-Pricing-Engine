"""Tests for day-count fraction conventions."""

from datetime import date

import pytest

from src.day_count import DayCountConvention, day_count_fraction


class TestACT360:
    def test_basic(self):
        d1, d2 = date(2024, 1, 1), date(2024, 7, 1)
        result = day_count_fraction(d1, d2, DayCountConvention.ACT_360)
        assert abs(result - 182 / 360) < 1e-10

    def test_leap_year(self):
        d1, d2 = date(2024, 2, 28), date(2024, 3, 1)
        result = day_count_fraction(d1, d2, DayCountConvention.ACT_360)
        assert abs(result - 2 / 360) < 1e-10

    def test_non_leap_year(self):
        d1, d2 = date(2025, 2, 28), date(2025, 3, 1)
        result = day_count_fraction(d1, d2, DayCountConvention.ACT_360)
        assert abs(result - 1 / 360) < 1e-10


class TestACT365:
    def test_full_year(self):
        d1, d2 = date(2025, 1, 1), date(2026, 1, 1)
        result = day_count_fraction(d1, d2, DayCountConvention.ACT_365)
        assert abs(result - 365 / 365) < 1e-10

    def test_leap_year_full(self):
        d1, d2 = date(2024, 1, 1), date(2025, 1, 1)
        result = day_count_fraction(d1, d2, DayCountConvention.ACT_365)
        assert abs(result - 366 / 365) < 1e-10


class TestACTACT:
    def test_same_year(self):
        d1, d2 = date(2025, 3, 1), date(2025, 9, 1)
        result = day_count_fraction(d1, d2, DayCountConvention.ACT_ACT)
        assert abs(result - 184 / 365) < 1e-10

    def test_cross_year(self):
        d1, d2 = date(2024, 7, 1), date(2025, 7, 1)
        result = day_count_fraction(d1, d2, DayCountConvention.ACT_ACT)
        # Jul 1 to Jan 1 = 184 days in 2024 (leap, 366); Jan 1 to Jul 1 = 181 days in 2025 (365)
        expected = 184 / 366 + 181 / 365
        assert abs(result - expected) < 1e-10

    def test_multi_year(self):
        d1, d2 = date(2023, 1, 1), date(2026, 1, 1)
        result = day_count_fraction(d1, d2, DayCountConvention.ACT_ACT)
        assert abs(result - 3.0) < 1e-10


class Test30360:
    def test_standard(self):
        d1, d2 = date(2025, 1, 15), date(2025, 7, 15)
        result = day_count_fraction(d1, d2, DayCountConvention.THIRTY_360)
        assert abs(result - 180 / 360) < 1e-10

    def test_day_31_adjustment(self):
        d1, d2 = date(2025, 1, 31), date(2025, 3, 31)
        result = day_count_fraction(d1, d2, DayCountConvention.THIRTY_360)
        assert abs(result - 60 / 360) < 1e-10

    def test_feb_end(self):
        d1, d2 = date(2025, 1, 30), date(2025, 2, 28)
        result = day_count_fraction(d1, d2, DayCountConvention.THIRTY_360)
        expected = (360 * 0 + 30 * 1 + (28 - 30)) / 360
        assert abs(result - expected) < 1e-10


class Test30E360:
    def test_european(self):
        d1, d2 = date(2025, 1, 31), date(2025, 3, 31)
        result = day_count_fraction(d1, d2, DayCountConvention.THIRTY_360_E)
        assert abs(result - 60 / 360) < 1e-10

    def test_both_31(self):
        d1, d2 = date(2025, 5, 31), date(2025, 7, 31)
        result = day_count_fraction(d1, d2, DayCountConvention.THIRTY_360_E)
        assert abs(result - 60 / 360) < 1e-10


class TestEdgeCases:
    def test_same_date_returns_zero(self):
        d = date(2025, 6, 15)
        for conv in DayCountConvention:
            assert day_count_fraction(d, d, conv) == 0.0

    def test_reversed_dates_raises(self):
        d1, d2 = date(2025, 6, 15), date(2025, 1, 1)
        with pytest.raises(ValueError):
            day_count_fraction(d1, d2, DayCountConvention.ACT_360)

    def test_one_day(self):
        d1, d2 = date(2025, 6, 15), date(2025, 6, 16)
        for conv in DayCountConvention:
            result = day_count_fraction(d1, d2, conv)
            assert result > 0

"""Tests for the bond pricing engine — invariants, edge cases, and numerical precision."""

from datetime import date

import pytest

from src.cash_flow import Frequency, generate_schedule
from src.day_count import DayCountConvention
from src.pricing import BondSpec, compute_ytm, full_pricing, price_bond


def _spec(
    face=1000, coupon=0.05, settlement=date(2025, 1, 15),
    maturity=date(2030, 6, 15), freq=Frequency.SEMI_ANNUAL,
    dc=DayCountConvention.ACT_ACT,
) -> BondSpec:
    return BondSpec(face, coupon, maturity, settlement, freq, dc)


class TestPriceYieldRoundTrip:
    """INVARIANT: price_bond(spec, compute_ytm(spec, P)) == P for any valid P."""

    @pytest.mark.parametrize("price", [900.0, 950.0, 1000.0, 1050.0, 1100.0])
    def test_round_trip(self, price):
        spec = _spec()
        ytm = compute_ytm(spec, price)
        recovered = price_bond(spec, ytm)
        assert abs(recovered - price) < 1e-6, f"Round-trip failed: {price} -> ytm={ytm} -> {recovered}"

    def test_round_trip_at_par(self):
        spec = _spec(coupon=0.05)
        price = price_bond(spec, 0.05)
        ytm = compute_ytm(spec, price)
        assert abs(ytm - 0.05) < 1e-8

    def test_round_trip_deep_discount(self):
        spec = _spec()
        price = 700.0
        ytm = compute_ytm(spec, price)
        recovered = price_bond(spec, ytm)
        assert abs(recovered - price) < 1e-6


class TestPricingMonotonicity:
    """INVARIANT: price is monotonically decreasing in yield."""

    def test_price_decreases_with_yield(self):
        spec = _spec()
        yields = [0.01, 0.03, 0.05, 0.07, 0.10, 0.15]
        prices = [price_bond(spec, y) for y in yields]
        for i in range(len(prices) - 1):
            assert prices[i] > prices[i + 1], f"Non-monotonic at ytm={yields[i+1]}"


class TestParBond:
    """INVARIANT: a par bond with coupon == ytm should price at face value."""

    @pytest.mark.parametrize("rate", [0.02, 0.05, 0.08, 0.12])
    def test_par_pricing(self, rate):
        spec = BondSpec(
            face_value=1000, coupon_rate=rate,
            maturity=date(2030, 1, 15), settlement=date(2025, 1, 15),
            frequency=Frequency.SEMI_ANNUAL, day_count=DayCountConvention.THIRTY_360,
        )
        price = price_bond(spec, rate)
        assert abs(price - 1000) < 0.5, f"Par bond priced at {price} for rate {rate}"


class TestZeroCoupon:
    def test_zero_coupon_pricing(self):
        spec = _spec(coupon=0.0, freq=Frequency.ZERO_COUPON)
        price = price_bond(spec, 0.05)
        assert price < 1000
        assert price > 0

    def test_zero_coupon_round_trip(self):
        spec = _spec(coupon=0.0, freq=Frequency.ZERO_COUPON)
        price = price_bond(spec, 0.06)
        ytm = compute_ytm(spec, price)
        assert abs(ytm - 0.06) < 1e-6


class TestFullPricing:
    def test_dirty_clean_relationship(self):
        spec = _spec()
        result = full_pricing(spec, ytm=0.05)
        assert abs(result.dirty_price - result.clean_price - result.accrued_interest) < 1e-6

    def test_duration_positive(self):
        spec = _spec()
        result = full_pricing(spec, ytm=0.05)
        assert result.macaulay_duration > 0
        assert result.modified_duration > 0
        assert result.modified_duration < result.macaulay_duration

    def test_convexity_positive(self):
        spec = _spec()
        result = full_pricing(spec, ytm=0.05)
        assert result.convexity > 0

    def test_dv01_positive(self):
        spec = _spec()
        result = full_pricing(spec, ytm=0.05)
        assert result.dv01 > 0

    def test_dv01_approximation(self):
        """DV01 should roughly equal modified_duration * price / 10000."""
        spec = _spec()
        result = full_pricing(spec, ytm=0.05)
        approx_dv01 = result.modified_duration * result.dirty_price / 10000
        assert abs(result.dv01 - approx_dv01) < 0.01


class TestCashFlowInvariants:
    def test_total_principal_equals_face(self):
        spec = _spec()
        flows = generate_schedule(
            spec.settlement, spec.maturity, spec.coupon_rate,
            spec.face_value, spec.frequency, spec.day_count,
        )
        total_principal = sum(cf.principal for cf in flows)
        assert abs(total_principal - spec.face_value) < 1e-10

    def test_dates_monotonically_increasing(self):
        spec = _spec()
        flows = generate_schedule(
            spec.settlement, spec.maturity, spec.coupon_rate,
            spec.face_value, spec.frequency, spec.day_count,
        )
        for i in range(len(flows) - 1):
            assert flows[i].date < flows[i + 1].date

    def test_all_dates_after_settlement(self):
        spec = _spec()
        flows = generate_schedule(
            spec.settlement, spec.maturity, spec.coupon_rate,
            spec.face_value, spec.frequency, spec.day_count,
        )
        for cf in flows:
            assert cf.date > spec.settlement

    def test_last_date_is_maturity(self):
        spec = _spec()
        flows = generate_schedule(
            spec.settlement, spec.maturity, spec.coupon_rate,
            spec.face_value, spec.frequency, spec.day_count,
        )
        assert flows[-1].date == spec.maturity

    def test_coupons_equal(self):
        spec = _spec()
        flows = generate_schedule(
            spec.settlement, spec.maturity, spec.coupon_rate,
            spec.face_value, spec.frequency, spec.day_count,
        )
        expected_coupon = spec.face_value * spec.coupon_rate / spec.frequency.value
        for cf in flows:
            assert abs(cf.coupon - expected_coupon) < 1e-10


class TestDayCountConventionImpact:
    """Different conventions should produce different prices for the same bond."""

    def test_conventions_differ(self):
        prices = {}
        for dc in DayCountConvention:
            spec = _spec(dc=dc)
            prices[dc] = price_bond(spec, 0.05)
        unique_prices = set(round(p, 4) for p in prices.values())
        assert len(unique_prices) > 1


class TestEdgeCases:
    def test_very_short_bond(self):
        spec = _spec(settlement=date(2025, 5, 1), maturity=date(2025, 6, 15))
        result = full_pricing(spec, ytm=0.05)
        assert result.dirty_price > 0
        assert result.macaulay_duration < 1.0

    def test_long_bond(self):
        spec = _spec(maturity=date(2055, 6, 15))
        result = full_pricing(spec, ytm=0.05)
        assert result.dirty_price > 0
        assert result.macaulay_duration > 10

    def test_high_coupon(self):
        spec = _spec(coupon=0.20)
        result = full_pricing(spec, ytm=0.05)
        assert result.dirty_price > 1000  # premium bond

    def test_very_low_yield(self):
        spec = _spec()
        result = full_pricing(spec, ytm=0.001)
        assert result.dirty_price > 1000

    def test_settlement_equals_maturity_raises(self):
        with pytest.raises(ValueError):
            spec = _spec(settlement=date(2025, 6, 15), maturity=date(2025, 6, 15))
            full_pricing(spec, ytm=0.05)

    @pytest.mark.parametrize("freq", list(Frequency))
    def test_all_frequencies(self, freq):
        coupon = 0.0 if freq == Frequency.ZERO_COUPON else 0.05
        spec = _spec(coupon=coupon, freq=freq)
        result = full_pricing(spec, ytm=0.05)
        assert result.dirty_price > 0

"""Price elasticity of demand modeling for bonds."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.pricing import BondSpec, price_bond


@dataclass(frozen=True, slots=True)
class ElasticityResult:
    price_elasticity: float
    yield_at_base: float
    price_at_base: float
    yield_at_shocked: float
    price_at_shocked: float
    price_sensitivity_curve: list[dict]


def compute_price_elasticity(
    spec: BondSpec,
    base_ytm: float,
    yield_shock_bps: float = 10.0,
) -> ElasticityResult:
    """
    Compute price elasticity of demand: % change in quantity demanded (price)
    per % change in yield.

    Uses central-difference approximation for numerical stability.
    """
    shock = yield_shock_bps / 10000.0

    p_base = price_bond(spec, base_ytm)
    p_up = price_bond(spec, base_ytm + shock)
    p_down = price_bond(spec, base_ytm - shock)

    dp = (p_up - p_down) / (2.0 * shock)
    elasticity = (dp / p_base) * (base_ytm / 1.0) if p_base != 0 else 0.0

    # Build sensitivity curve: price vs yield across a range
    ytm_range = np.linspace(max(0.001, base_ytm - 0.03), base_ytm + 0.03, 50)
    curve = []
    for y in ytm_range:
        p = price_bond(spec, float(y))
        curve.append({"yield_pct": round(float(y) * 100, 4), "price": round(p, 4)})

    return ElasticityResult(
        price_elasticity=round(elasticity, 8),
        yield_at_base=base_ytm,
        price_at_base=round(p_base, 8),
        yield_at_shocked=base_ytm + shock,
        price_at_shocked=round(p_up, 8),
        price_sensitivity_curve=curve,
    )


def scenario_analysis(
    spec: BondSpec,
    base_ytm: float,
    shocks_bps: list[float],
) -> list[dict]:
    """Run multiple yield shock scenarios and return price impact."""
    base_price = price_bond(spec, base_ytm)
    results = []
    for shock in shocks_bps:
        shocked_ytm = base_ytm + shock / 10000.0
        if shocked_ytm <= -0.5:
            continue
        shocked_price = price_bond(spec, shocked_ytm)
        pnl = shocked_price - base_price
        pnl_pct = (pnl / base_price) * 100 if base_price != 0 else 0.0
        results.append({
            "shock_bps": shock,
            "new_ytm_pct": round(shocked_ytm * 100, 4),
            "new_price": round(shocked_price, 4),
            "pnl": round(pnl, 4),
            "pnl_pct": round(pnl_pct, 4),
        })
    return results

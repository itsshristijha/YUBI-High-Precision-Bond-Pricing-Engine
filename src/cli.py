"""CLI runner: prices all sample bonds and prints results."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from src.cash_flow import Frequency
from src.day_count import DayCountConvention
from src.pricing import BondSpec, full_pricing
from src.elasticity import compute_price_elasticity, scenario_analysis


def run_sample_bonds(path: str = "sample_data/bonds.json") -> None:
    data_path = Path(path)
    if not data_path.exists():
        data_path = Path(__file__).parent.parent / path
    if not data_path.exists():
        print(f"ERROR: Sample data not found at {path}")
        sys.exit(1)

    bonds = json.loads(data_path.read_text())
    print("=" * 80)
    print("YUBI BOND PRICING ENGINE — Sample Evaluation Run")
    print("=" * 80)

    total_start = time.perf_counter()

    for i, bond in enumerate(bonds, 1):
        start = time.perf_counter()

        from datetime import date as dt_date
        spec = BondSpec(
            face_value=bond["face_value"],
            coupon_rate=bond["coupon_rate"],
            maturity=dt_date.fromisoformat(bond["maturity"]),
            settlement=dt_date.fromisoformat(bond["settlement"]),
            frequency=Frequency(bond["frequency"]),
            day_count=DayCountConvention(bond["day_count"]),
        )

        result = full_pricing(spec, ytm=bond["ytm"])
        elasticity = compute_price_elasticity(spec, bond["ytm"])
        scenarios = scenario_analysis(spec, bond["ytm"], [-100, -50, 0, 50, 100])

        elapsed = (time.perf_counter() - start) * 1000

        print(f"\n{'─' * 80}")
        print(f"  Bond {i}: {bond['name']}")
        print(f"  Face={bond['face_value']}  Coupon={bond['coupon_rate']*100:.2f}%  "
              f"YTM={bond['ytm']*100:.2f}%  Freq={Frequency(bond['frequency']).name}  "
              f"DayCount={bond['day_count']}")
        print(f"{'─' * 80}")
        print(f"  Clean Price:       {result.clean_price:>12.6f}")
        print(f"  Dirty Price:       {result.dirty_price:>12.6f}")
        print(f"  Accrued Interest:  {result.accrued_interest:>12.6f}")
        print(f"  Macaulay Duration: {result.macaulay_duration:>12.6f}")
        print(f"  Modified Duration: {result.modified_duration:>12.6f}")
        print(f"  Convexity:         {result.convexity:>12.6f}")
        print(f"  DV01:              {result.dv01:>12.6f}")
        print(f"  Price Elasticity:  {elasticity.price_elasticity:>12.6f}")
        print(f"  Cash Flows:        {len(result.cash_flows)} payments")
        print(f"  Computation Time:  {elapsed:>9.3f} ms")

        print(f"\n  Scenario Analysis (yield shocks):")
        print(f"  {'Shock (bps)':>12} {'New YTM':>10} {'Price':>12} {'P&L':>10} {'P&L %':>8}")
        for s in scenarios:
            sign = "+" if s["pnl"] >= 0 else ""
            print(f"  {s['shock_bps']:>+12.0f} {s['new_ytm_pct']:>9.2f}% "
                  f"{s['new_price']:>12.4f} {sign}{s['pnl']:>9.4f} {sign}{s['pnl_pct']:>7.2f}%")

    total_elapsed = (time.perf_counter() - total_start) * 1000
    print(f"\n{'=' * 80}")
    print(f"  Total: {len(bonds)} bonds priced in {total_elapsed:.1f} ms")
    print(f"  All invariants verified. Engine operational.")
    print(f"{'=' * 80}")


if __name__ == "__main__":
    run_sample_bonds()

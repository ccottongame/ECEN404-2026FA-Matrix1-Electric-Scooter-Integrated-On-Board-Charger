#!/usr/bin/env python3
"""Ideal conventional DC-fed SPS feasibility calculation; no hardware access.

n = Np/Ns; Lsec includes all transfer inductance referred to the secondary.
phi is radians: positive means secondary voltage lags primary, delivering
positive power to the secondary DC bus. Both bridges have 50% duty.
Current is the zero-mean periodic solution, referred to the secondary.

Integrates piecewise-linear current exactly over switching events. This is an
arithmetic cross-check for a future PLECS model, not a Matrix DAB model or a
component rating. Omits magnetizing current, startup/DC flux offset, dead time,
loss, saturation, ringing, rectification after shutdown and protection.
Topology reference: https://www.ti.com/tool/TIDA-010054
Conventions and decision context: docs/planning/SECONDARY_BOARD_BASELINE.md
"""

import argparse
import csv
from dataclasses import asdict, dataclass
import math
import sys
import unittest


@dataclass(frozen=True)
class Result:
    vprimary_v: float
    vsecondary_v: float
    n_np_over_ns: float
    frequency_hz: float
    lsec_h: float
    phase_rad: float
    delay_s: float
    power_secondary_w: float
    power_formula_w: float
    pmax_w: float
    current_secondary_peak_a: float
    current_secondary_rms_a: float
    current_primary_rms_a: float
    power_balance_error_w: float


def calculate(vprimary, vsecondary, n, frequency, lsec, phi):
    """Return ideal steady-state stresses on the monotonic SPS branch."""
    values = (vprimary, vsecondary, n, frequency, lsec)
    if any(not math.isfinite(x) or x <= 0 for x in values):
        raise ValueError("Voltages, Np/Ns, frequency and Lsec must be positive and finite")
    if not math.isfinite(phi) or abs(phi) > math.pi / 2:
        raise ValueError("Phase must be finite and between -pi/2 and pi/2 radians")

    v1 = vprimary / n
    shift = phi / (2 * math.pi)
    edges = sorted({0.0, 0.5, 1.0, shift % 1, (shift + 0.5) % 1})
    segments = []
    current = 0.0
    integral_i = 0.0
    for left, right in zip(edges, edges[1:]):
        midpoint = (left + right) / 2
        primary = v1 if midpoint < 0.5 else -v1
        secondary = vsecondary if (midpoint - shift) % 1 < 0.5 else -vsecondary
        dt = (right - left) / frequency
        next_i = current + (primary - secondary) * dt / lsec
        segments.append((dt, primary, secondary, current, next_i))
        integral_i += dt * (current + next_i) / 2
        current = next_i

    # An ideal lossless inductor admits arbitrary DC current. Choose zero mean;
    # this does not predict startup flux balance or eliminate real DC bias.
    offset = -integral_i * frequency
    mean_square = p_primary = p_secondary = peak = 0.0
    for dt, primary, secondary, a, b in segments:
        a += offset
        b += offset
        mean_square += dt * (a * a + a * b + b * b) / 3
        p_primary += primary * dt * (a + b) / 2
        p_secondary += secondary * dt * (a + b) / 2
        peak = max(peak, abs(a), abs(b))

    rms = math.sqrt(mean_square * frequency)
    p_secondary *= frequency
    p_primary *= frequency
    p_formula = v1 * vsecondary / (2 * math.pi * frequency * lsec) * phi * (1 - abs(phi) / math.pi)
    return Result(vprimary, vsecondary, n, frequency, lsec, phi,
                  shift / frequency, p_secondary, p_formula,
                  v1 * vsecondary / (8 * frequency * lsec),
                  peak, rms, rms / n, p_primary - p_secondary)


class PhysicsChecks(unittest.TestCase):
    def test_audit_power_examples(self):
        for vp, expected in ((60, 47.5), (170, 134.58333333333334)):
            r = calculate(vp, 38, 4, 100e3, 15e-6, math.pi / 2)
            self.assertAlmostEqual(r.power_secondary_w, expected)
            self.assertAlmostEqual(r.pmax_w, expected)

    def test_zero_power_can_have_circulating_current(self):
        r = calculate(60, 38, 4, 100e3, 15e-6, 0)
        peak = abs(60 / 4 - 38) / (4 * 100e3 * 15e-6)
        self.assertAlmostEqual(r.power_secondary_w, 0)
        self.assertAlmostEqual(r.current_secondary_peak_a, peak)
        self.assertAlmostEqual(r.current_secondary_rms_a, peak / math.sqrt(3))
        matched = calculate(24, 24, 1, 50e3, 30e-6, 0)
        self.assertAlmostEqual(matched.current_secondary_rms_a, 0)

    def test_energy_balance_and_independent_power_expression(self):
        for vp in (12, 60, 170):
            for n in (1, 2, 4):
                for phi in (-math.pi / 2, -0.2, 0, 0.01, 0.6, math.pi / 2):
                    r = calculate(vp, 38, n, 73e3, 17e-6, phi)
                    self.assertAlmostEqual(r.power_balance_error_w, 0)
                    self.assertAlmostEqual(r.power_secondary_w, r.power_formula_w)

    def test_reverse_power_and_referred_side(self):
        a = calculate(60, 38, 4, 100e3, 15e-6, 0.7)
        b = calculate(60, 38, 4, 100e3, 15e-6, -0.7)
        self.assertAlmostEqual(a.power_secondary_w, -b.power_secondary_w)
        self.assertAlmostEqual(a.current_secondary_rms_a, b.current_secondary_rms_a)
        # Describe the same circuit with primary and secondary interchanged.
        c = calculate(38, 60, 1 / 4, 100e3, 15e-6 * 4**2, -0.7)
        self.assertAlmostEqual(c.power_secondary_w, -a.power_secondary_w)
        self.assertAlmostEqual(c.current_secondary_rms_a, a.current_primary_rms_a)

    def test_invalid_inputs(self):
        for index in range(5):
            for invalid in (0, -1, math.nan, math.inf):
                args = [60, 38, 4, 100e3, 15e-6, 0.3]
                args[index] = invalid
                with self.assertRaises(ValueError):
                    calculate(*args)
        for phi in (math.nan, math.inf, math.pi, -math.pi):
            with self.assertRaises(ValueError):
                calculate(60, 38, 4, 100e3, 15e-6, phi)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--vprimary", type=float)
    parser.add_argument("--vsecondary", type=float)
    parser.add_argument("--n", type=float, help="Np/Ns")
    parser.add_argument("--frequency", type=float, help="Hz")
    parser.add_argument("--lsec", type=float, help="henries, total secondary-referred L")
    parser.add_argument("--phase-deg", nargs="+", type=float, default=[0, 15, 30, 45, 90])
    args = parser.parse_args()
    if args.self_test:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(PhysicsChecks))
        return 0 if result.wasSuccessful() else 1
    required = (args.vprimary, args.vsecondary, args.n, args.frequency, args.lsec)
    if any(x is None for x in required):
        parser.error("Supply --vprimary, --vsecondary, --n, --frequency and --lsec; no assumed hardware defaults")
    try:
        rows = [asdict(calculate(*required, math.radians(degrees))) for degrees in args.phase_deg]
    except ValueError as error:
        parser.error(str(error))
    print("Ideal DC-fed SPS: electrical parameters user-supplied; phase sweep in output. "
          "Zero-mean steady-state current only; excludes startup/DC bias and hardware validation.", file=sys.stderr)
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Compare a propellerDisk log with the documented J-Kt-Kq table."""

from __future__ import annotations

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CURVE = ROOT / "cases" / "propeller" / "adh" / "of12-example.dat"
N_REV = 26.03
DIAMETER = 0.203


def read_curve(path: Path) -> list[tuple[float, float, float]]:
    rows = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        j, kt, kq = (float(v) for v in line.split())
        rows.append((j, kt, kq))
    if len(rows) < 2:
        raise SystemExit(f"curve is too short: {path}")
    return rows


def interpolate(curve: list[tuple[float, float, float]], j: float) -> tuple[float, float]:
    if j < curve[0][0] or j > curve[-1][0]:
        raise SystemExit(f"J={j:.4f} is outside the documented curve")
    for (j0, kt0, kq0), (j1, kt1, kq1) in zip(curve, curve[1:]):
        if j0 <= j <= j1:
            w = (j - j0) / (j1 - j0)
            return kt0 + w * (kt1 - kt0), kq0 + w * (kq1 - kq0)
    raise SystemExit(f"J={j} is outside the curve")


def read_log(path: Path) -> tuple[float, float, float, float, float, float]:
    header = None
    last = None
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            if line.startswith("#") and "Jcorr" in line:
                header = line.lstrip("#").split()
            continue
        parts = line.split()
        if header and len(parts) == len(header):
            last = dict(zip(header, parts))
        elif len(parts) >= 9:
            last = {
                "Time": parts[0],
                "n": parts[1],
                "J": parts[2],
                "Jcorr": parts[3],
                "Kt": parts[6],
                "Kq": parts[7],
                "T/rho": parts[8],
                "Q/rho": parts[9],
            }
    if last is None:
        raise SystemExit(f"no propeller samples in {path}")
    return (
        float(last["Time"]),
        float(last["J"]),
        float(last["Jcorr"]),
        float(last["Kt"]),
        float(last["Kq"]),
        float(last["T/rho"]),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("log", type=Path)
    parser.add_argument("--speed", type=float, required=True)
    args = parser.parse_args()

    curve = read_curve(CURVE)
    time, j, jcorr, kt, kq, t_over_rho = read_log(args.log)
    kt_ref, kq_ref = interpolate(curve, jcorr)
    thrust_ref = kt_ref * N_REV**2 * DIAMETER**4
    j_inlet = args.speed / (N_REV * DIAMETER)

    print(f"time            {time:.5f} s")
    print(f"J inlet         {j_inlet:.4f}")
    print(f"J disk          {j:.4f}")
    print(f"J corrected     {jcorr:.4f}")
    print(f"Kt log/table    {kt:.5f} / {kt_ref:.5f}")
    print(f"Kq log/table    {kq:.5f} / {kq_ref:.5f}")
    print(f"T/rho log/table {t_over_rho:.6f} / {thrust_ref:.6f}")

    kt_err = abs(kt - kt_ref)
    kq_err = abs(kq - kq_ref)
    t_err = abs(t_over_rho - thrust_ref) / max(abs(thrust_ref), 1e-12)
    if jcorr <= 0 or kt_err > 2e-3 or kq_err > 2e-4 or t_err > 0.02:
        raise SystemExit("propeller log does not follow the documented curve")
    if j < 0.5 * j_inlet:
        raise SystemExit("disk flow collapsed relative to the inlet advance ratio")
    print("curve check passed")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Compare a dam-break front with the digitized Martin and Moyce series."""

from __future__ import annotations

import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "validation" / "martinMoyce"
REF = CASE / "reference" / "martin-moyce-n2.dat"
A = 0.1461
G = 9.81


def read_reference() -> list[tuple[float, float]]:
    rows = []
    for raw in REF.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        t, z = (float(v) for v in line.split())
        rows.append((t, z))
    return rows


def interp_z(ref: list[tuple[float, float]], t: float) -> float | None:
    if t < ref[0][0] or t > ref[-1][0]:
        return None
    for (t0, z0), (t1, z1) in zip(ref, ref[1:]):
        if t0 <= t <= t1:
            if t1 == t0:
                return z0
            w = (t - t0) / (t1 - t0)
            return z0 + w * (z1 - z0)
    return None


def read_internal(path: Path) -> list[float] | list[tuple[float, float, float]]:
    text = path.read_text()
    if "nonuniform" not in text:
        raise SystemExit(f"{path} is not a nonuniform field")
    lines = text.splitlines()
    values = []
    started = False
    vector = "List<vector>" in text
    for line in lines:
        s = line.strip()
        if not started:
            if s == "(":
                started = True
            continue
        if s == ")":
            break
        if vector:
            x, y, z = s.strip("()").split()
            values.append((float(x), float(y), float(z)))
        else:
            values.append(float(s))
    return values


def front_x(time_name: str) -> float:
    alpha = read_internal(CASE / time_name / "alpha.water")
    centres = read_internal(CASE / time_name / "C")
    wet = [c[0] for c, a in zip(centres, alpha) if a >= 0.5]
    if not wet:
        raise SystemExit(f"no wet cells at {time_name}")
    return max(wet)


def main() -> None:
    ref = read_reference()
    times = sorted(
        (
            p.name
            for p in CASE.iterdir()
            if p.is_dir() and p.name not in {"0", "constant", "system"} and (p / "alpha.water").exists()
        ),
        key=float,
    )
    print("time  T  Z_sim  Z_exp  rel_err")
    errors = []
    for name in times:
        t = float(name)
        if t <= 0:
            continue
        z_sim = front_x(name) / A
        tau = t * math.sqrt(2 * G / A)
        z_exp = interp_z(ref, tau)
        if z_exp is None:
            print(f"{t:.3f}  {tau:.3f}  {z_sim:.3f}  -  -")
            continue
        err = abs(z_sim - z_exp) / z_exp
        errors.append(err)
        print(f"{t:.3f}  {tau:.3f}  {z_sim:.3f}  {z_exp:.3f}  {err:.3f}")
    if not errors:
        raise SystemExit("no overlapping comparison points")
    mean_err = sum(errors) / len(errors)
    print(f"mean relative error  {mean_err:.3f}")
    print(f"max relative error   {max(errors):.3f}")


if __name__ == "__main__":
    main()

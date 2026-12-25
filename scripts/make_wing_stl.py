#!/usr/bin/env python3
"""Build a closed wing STL in the flight coordinate system.

Source profile points are stored as (chord, thickness, 0) in wing_coords.txt.
Default profile is NACA 4412. The generated surface uses:
  X: chord, positive downstream
  Y: span
  Z: vertical, positive up

Positive --alpha is nose-up about the quarter-chord. After rotation the
lowest point of the profile is placed at z = height above the waterline z = 0.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COORDS = ROOT / "constant" / "geometry" / "wing_coords.txt"
OUT = ROOT / "constant" / "geometry" / "wing.stl"

# Finite wing. Tips stay inside the domain, with a gap to each side boundary.
Y_MIN = 0.10
Y_MAX = 1.30
# Span stations keep side triangles from stretching across the whole span.
SPAN_STEP = 0.04
# Pitch rotation centre on the chord line, fraction of chord from the LE.
PITCH_X = 0.25


def read_profile(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    blocks: list[list[tuple[float, float]]] = [[]]
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            if not line and blocks[-1]:
                blocks.append([])
            continue
        x, y, _z = (float(v) for v in line.strip("()").split())
        blocks[-1].append((x, y))
    blocks = [b for b in blocks if b]
    if len(blocks) != 2:
        raise SystemExit(f"expected upper and lower profile blocks in {path}")
    upper, lower = blocks
    return upper, lower


def pitch_point(x: float, z: float, alpha_deg: float, xc: float, zc: float) -> tuple[float, float]:
    """Nose-up pitch about (xc, zc). Freestream is +X."""
    a = math.radians(alpha_deg)
    xr = x - xc
    zr = z - zc
    return (
        xc + xr * math.cos(a) + zr * math.sin(a),
        zc - xr * math.sin(a) + zr * math.cos(a),
    )


def place_profile(
    upper: list[tuple[float, float]],
    lower: list[tuple[float, float]],
    height: float,
    alpha_deg: float,
) -> tuple[list[tuple[float, float]], list[tuple[float, float]], list[tuple[float, float]], float, float]:
    if len(upper) != len(lower):
        raise SystemExit("upper and lower profile stations must match")

    def height_at(stations: list[tuple[float, float]], x_ref: float) -> float:
        if x_ref <= stations[0][0]:
            return stations[0][1]
        if x_ref >= stations[-1][0]:
            return stations[-1][1]
        for (x0, z0), (x1, z1) in zip(stations, stations[1:]):
            if x0 <= x_ref <= x1:
                t = 0.0 if x1 == x0 else (x_ref - x0) / (x1 - x0)
                return z0 + t * (z1 - z0)
        raise SystemExit(f"could not interpolate profile height at x={x_ref}")

    # Mean surface height at the quarter-chord of the source section.
    zc = 0.5 * (height_at(upper, PITCH_X) + height_at(lower, PITCH_X))
    upper_r = [pitch_point(x, z, alpha_deg, PITCH_X, zc) for x, z in upper]
    lower_r = [pitch_point(x, z, alpha_deg, PITCH_X, zc) for x, z in lower]
    profile_r = close_profile(upper_r, lower_r)
    z_min = min(z for _x, z in profile_r)
    shift = height - z_min
    upper_xz = [(x, z + shift) for x, z in upper_r]
    lower_xz = [(x, z + shift) for x, z in lower_r]
    profile_xz = [(x, z + shift) for x, z in profile_r]
    pitch_z = zc + shift
    return profile_xz, upper_xz, lower_xz, PITCH_X, pitch_z


def close_profile(
    upper: list[tuple[float, float]], lower: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    # Upper surface LE -> TE, then lower surface TE -> LE.
    profile = list(upper)
    lower_rev = list(reversed(lower))
    if lower_rev and profile and lower_rev[0] == profile[-1]:
        lower_rev = lower_rev[1:]
    if lower_rev and profile and lower_rev[-1] == profile[0]:
        lower_rev = lower_rev[:-1]
    profile.extend(lower_rev)
    if len(profile) < 3:
        raise SystemExit("profile is too short")
    return profile


def signed_volume(triangles: list[tuple[tuple[float, float, float], ...]]) -> float:
    vol = 0.0
    for a, b, c in triangles:
        vol += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
    return vol / 6.0


def facet(n, a, b, c) -> str:
    return (
        f"  facet normal {n[0]:.8e} {n[1]:.8e} {n[2]:.8e}\n"
        f"    outer loop\n"
        f"      vertex {a[0]:.8e} {a[1]:.8e} {a[2]:.8e}\n"
        f"      vertex {b[0]:.8e} {b[1]:.8e} {b[2]:.8e}\n"
        f"      vertex {c[0]:.8e} {c[1]:.8e} {c[2]:.8e}\n"
        f"    endloop\n"
        f"  endfacet\n"
    )


def normal(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    mag = (nx * nx + ny * ny + nz * nz) ** 0.5
    if mag == 0:
        return (0.0, 0.0, 0.0)
    return (nx / mag, ny / mag, nz / mag)


def span_stations(y_min: float, y_max: float) -> list[float]:
    span = y_max - y_min
    count = max(1, int(round(span / SPAN_STEP)))
    return [y_min + span * i / count for i in range(count + 1)]


def _same(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return abs(a[0] - b[0]) < 1e-12 and abs(a[1] - b[1]) < 1e-12


def cap_triangles(
    upper: list[tuple[float, float]],
    lower: list[tuple[float, float]],
    y_min: float,
    y_max: float,
):
    if len(upper) != len(lower):
        raise SystemExit("upper and lower profile stations must match")
    tris = []
    for i in range(len(upper) - 1):
        u0, u1 = upper[i], upper[i + 1]
        l0, l1 = lower[i], lower[i + 1]
        quads = []
        if _same(u0, l0) and not _same(u1, l1):
            quads.append((u0, u1, l1))
        elif _same(u1, l1) and not _same(u0, l0):
            quads.append((u0, u1, l0))
        elif not _same(u0, l0) and not _same(u1, l1):
            quads.append((u0, u1, l1))
            quads.append((u0, l1, l0))
        for a, b, c in quads:
            # Outward normal on y_min points toward -Y: reverse the cap winding.
            tris.append(((a[0], y_min, a[1]), (c[0], y_min, c[1]), (b[0], y_min, b[1])))
            tris.append(((a[0], y_max, a[1]), (b[0], y_max, b[1]), (c[0], y_max, c[1])))
    return tris


def build_triangles(
    profile_xz: list[tuple[float, float]],
    upper: list[tuple[float, float]],
    lower: list[tuple[float, float]],
    y_min: float,
    y_max: float,
):
    n = len(profile_xz)
    tris = []
    stations = span_stations(y_min, y_max)

    # Side walls, split along the span so no triangle runs from tip to tip.
    for y0, y1 in zip(stations, stations[1:]):
        for i in range(n):
            x0, z0 = profile_xz[i]
            x1, z1 = profile_xz[(i + 1) % n]
            a = (x0, y0, z0)
            b = (x1, y0, z1)
            c = (x1, y1, z1)
            d = (x0, y1, z0)
            tris.append((a, b, c))
            tris.append((a, c, d))

    tris.extend(cap_triangles(upper, lower, y_min, y_max))
    return tris


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--height", type=float, default=0.10, help="gap from waterline to lowest wing point, m")
    parser.add_argument(
        "--alpha",
        type=float,
        default=0.0,
        help="angle of attack, deg, nose-up positive about the quarter-chord",
    )
    parser.add_argument("--ymin", type=float, default=Y_MIN)
    parser.add_argument("--ymax", type=float, default=Y_MAX)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    if args.height <= 0:
        raise SystemExit("height must be positive")
    if args.ymax <= args.ymin:
        raise SystemExit("ymax must be greater than ymin")

    upper, lower = read_profile(COORDS)
    profile_xz, upper_xz, lower_xz, pitch_x, pitch_z = place_profile(
        upper, lower, args.height, args.alpha
    )

    tris = build_triangles(profile_xz, upper_xz, lower_xz, args.ymin, args.ymax)
    if signed_volume(tris) < 0:
        tris = [(a, c, b) for a, b, c in tris]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as fh:
        fh.write("solid wing\n")
        for a, b, c in tris:
            fh.write(facet(normal(a, b, c), a, b, c))
        fh.write("endsolid wing\n")

    xs = [p[0] for p in profile_xz]
    zs = [p[1] for p in profile_xz]
    print(
        f"wrote {args.output}  h={args.height:.4f} m  alpha={args.alpha:.3f} deg  "
        f"CofR=({pitch_x:.4f},{0.5 * (args.ymin + args.ymax):.4f},{pitch_z:.4f})  "
        f"x=[{min(xs):.4f},{max(xs):.4f}]  "
        f"y=[{args.ymin:.4f},{args.ymax:.4f}]  "
        f"z=[{min(zs):.4f},{max(zs):.4f}]  "
        f"triangles={len(tris)}"
    )


if __name__ == "__main__":
    main()

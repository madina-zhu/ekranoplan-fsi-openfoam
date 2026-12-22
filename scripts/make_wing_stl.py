#!/usr/bin/env python3
"""Build a closed wing STL in the flight coordinate system.

Source profile points are stored as (chord, thickness, 0) in wing_coords.txt.
The generated surface uses:
  X: chord, positive downstream
  Y: span
  Z: vertical, positive up

The lowest point of the profile is placed at z = height above the waterline z = 0.
"""

from __future__ import annotations

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COORDS = ROOT / "constant" / "geometry" / "wing_coords.txt"
OUT = ROOT / "constant" / "geometry" / "wing.stl"

# Default section occupies y in [0, 0.10]. The STL must pierce both side planes.
Y_MIN = -0.02
Y_MAX = 0.12


def read_profile(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    blocks: list[list[tuple[float, float]]] = [[]]
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line:
            if blocks[-1]:
                blocks.append([])
            continue
        x, y, _z = (float(v) for v in line.strip("()").split())
        blocks[-1].append((x, y))
    blocks = [b for b in blocks if b]
    if len(blocks) != 2:
        raise SystemExit(f"expected upper and lower profile blocks in {path}")
    upper, lower = blocks
    return upper, lower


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


def build_triangles(profile_xz: list[tuple[float, float]], y_min: float, y_max: float):
    n = len(profile_xz)
    tris = []

    # Side walls
    for i in range(n):
        x0, z0 = profile_xz[i]
        x1, z1 = profile_xz[(i + 1) % n]
        a = (x0, y_min, z0)
        b = (x1, y_min, z1)
        c = (x1, y_max, z1)
        d = (x0, y_max, z0)
        tris.append((a, b, c))
        tris.append((a, c, d))

    # Caps: fan from the profile centroid
    cx = sum(p[0] for p in profile_xz) / n
    cz = sum(p[1] for p in profile_xz) / n
    c_min = (cx, y_min, cz)
    c_max = (cx, y_max, cz)
    for i in range(n):
        x0, z0 = profile_xz[i]
        x1, z1 = profile_xz[(i + 1) % n]
        # Outward normal on y_min points toward -Y: reverse the fan winding.
        tris.append((c_min, (x1, y_min, z1), (x0, y_min, z0)))
        tris.append((c_max, (x0, y_max, z0), (x1, y_max, z1)))
    return tris


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--height", type=float, default=0.10, help="gap from waterline to lowest wing point, m")
    parser.add_argument("--ymin", type=float, default=Y_MIN)
    parser.add_argument("--ymax", type=float, default=Y_MAX)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    if args.height <= 0:
        raise SystemExit("height must be positive")
    if args.ymax <= args.ymin:
        raise SystemExit("ymax must be greater than ymin")

    upper, lower = read_profile(COORDS)
    profile = close_profile(upper, lower)
    z_min = min(z for _x, z in profile)
    profile_xz = [(x, z - z_min + args.height) for x, z in profile]

    tris = build_triangles(profile_xz, args.ymin, args.ymax)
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
        f"wrote {args.output}  h={args.height:.4f} m  "
        f"x=[{min(xs):.4f},{max(xs):.4f}]  "
        f"y=[{args.ymin:.4f},{args.ymax:.4f}]  "
        f"z=[{min(zs):.4f},{max(zs):.4f}]  "
        f"triangles={len(tris)}"
    )


if __name__ == "__main__":
    main()

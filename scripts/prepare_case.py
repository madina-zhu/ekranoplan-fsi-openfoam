#!/usr/bin/env python3
"""Place the wing at a given height and angle of attack and update force references."""

from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from wing_geom import AREF, CHORD, MID_Y, Y_MAX, Y_MIN  # noqa: E402


def load_make_wing():
    path = ROOT / "scripts" / "make_wing_stl.py"
    spec = importlib.util.spec_from_file_location("make_wing_stl", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--height", type=float, required=True, help="clearance h, m")
    parser.add_argument(
        "--alpha",
        type=float,
        default=0.0,
        help="angle of attack, deg, nose-up positive",
    )
    args = parser.parse_args()

    make_wing = load_make_wing()
    upper, lower = make_wing.read_profile(make_wing.COORDS)
    _profile, upper_xz, lower_xz, pitch_x, pitch_z = make_wing.place_profile(
        upper, lower, args.height, args.alpha
    )
    xs = [p[0] for p in upper_xz + lower_xz]
    zs = [p[1] for p in upper_xz + lower_xz]
    x_min, x_max = min(xs), max(xs)
    z_min, z_max = min(zs), max(zs)

    def z_range(x_lo: float, x_hi: float) -> tuple[float, float]:
        local = [z for x, z in upper_xz + lower_xz if x_lo <= x <= x_hi]
        return min(local), max(local)

    # Level-4 edge boxes cover only the local profile height, not the whole profile.
    le_lo, le_hi = z_range(x_min, x_min + 0.08)
    te_lo, te_hi = z_range(x_max - 0.10, x_max)

    subprocess.check_call(
        [
            sys.executable,
            str(ROOT / "scripts" / "make_wing_stl.py"),
            "--height",
            str(args.height),
            "--alpha",
            str(args.alpha),
            "--ymin",
            str(Y_MIN),
            "--ymax",
            str(Y_MAX),
        ]
    )

    functions = ROOT / "system" / "functions"
    text = functions.read_text()
    lines = []
    for line in text.splitlines():
        if line.strip().startswith("CofR"):
            lines.append(f"    CofR            ({pitch_x:.4f} {MID_Y:.4f} {pitch_z:.4f});")
        elif line.strip().startswith("Aref"):
            lines.append(f"    Aref            {AREF:.4f};")
        else:
            lines.append(line)
    functions.write_text("\n".join(lines) + "\n")

    # Refinement boxes follow the placed, pitched wing.
    snappy = ROOT / "system" / "snappyHexMeshDict"
    text = snappy.read_text()
    boxes = {
        "gapBox": (
            f"        min  ({x_min - 0.05:.4f}  0.08 -0.0100);",
            f"        max  ({x_max + 0.15:.4f}  1.32  {args.height + 0.02:.4f});",
        ),
        "leadingEdgeBox": (
            f"        min  ({x_min - 0.02:.4f}  0.08  {le_lo - 0.015:.4f});",
            f"        max  ({x_min + 0.08:.4f}  1.32  {le_hi + 0.015:.4f});",
        ),
        "trailingEdgeBox": (
            f"        min  ({x_max - 0.08:.4f}  0.08  {te_lo - 0.015:.4f});",
            f"        max  ({x_max + 0.04:.4f}  1.32  {te_hi + 0.015:.4f});",
        ),
        "tipMinBox": (
            f"        min  ({x_max - 0.10:.4f}  0.08  {te_lo - 0.015:.4f});",
            f"        max  ({x_max + 0.04:.4f}  0.14  {te_hi + 0.03:.4f});",
        ),
        "tipMaxBox": (
            f"        min  ({x_max - 0.10:.4f}  1.26  {te_lo - 0.015:.4f});",
            f"        max  ({x_max + 0.04:.4f}  1.32  {te_hi + 0.03:.4f});",
        ),
    }
    for name, (min_line, max_line) in boxes.items():
        start = text.find(name)
        if start < 0:
            raise SystemExit(f"{name} is missing from snappyHexMeshDict")
        end = text.find("}", start)
        block = text[start:end]
        updated = []
        for line in block.splitlines():
            stripped = line.strip()
            if stripped.startswith("min"):
                updated.append(min_line)
            elif stripped.startswith("max"):
                updated.append(max_line)
            else:
                updated.append(line)
        text = text[:start] + "\n".join(updated) + text[end:]
    snappy.write_text(text)

    marker = ROOT / "constant" / "caseHeight"
    marker.write_text(f"{args.height:.6f}\n")
    alpha_marker = ROOT / "constant" / "caseAlpha"
    alpha_marker.write_text(f"{args.alpha:.6f}\n")
    print(
        f"case prepared for h = {args.height:.4f} m, alpha = {args.alpha:.3f} deg, "
        f"h/c = {args.height / CHORD:.4f}, CofR z = {pitch_z:.4f} m"
    )


if __name__ == "__main__":
    main()

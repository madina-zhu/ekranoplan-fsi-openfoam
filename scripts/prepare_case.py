#!/usr/bin/env python3
"""Place the wing at a given height and update force reference data."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from wing_geom import AREF, CHORD, MID_Y, Y_MAX, Y_MIN  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--height", type=float, required=True, help="clearance h, m")
    args = parser.parse_args()

    subprocess.check_call(
        [
            sys.executable,
            str(ROOT / "scripts" / "make_wing_stl.py"),
            "--height",
            str(args.height),
            "--ymin",
            str(Y_MIN),
            "--ymax",
            str(Y_MAX),
        ]
    )

    # Quarter-chord reference point at mid-span.
    z_ref = args.height + 0.06
    functions = ROOT / "system" / "functions"
    text = functions.read_text()
    lines = []
    for line in text.splitlines():
        if line.strip().startswith("CofR"):
            lines.append(f"    CofR            (0.25 {MID_Y:.4f} {z_ref:.4f});")
        elif line.strip().startswith("Aref"):
            lines.append(f"    Aref            {AREF:.4f};")
        else:
            lines.append(line)
    functions.write_text("\n".join(lines) + "\n")

    marker = ROOT / "constant" / "caseHeight"
    marker.write_text(f"{args.height:.6f}\n")
    print(f"case prepared for h = {args.height:.4f} m, h/c = {args.height / CHORD:.4f}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Set debug mass and centre of mass for the finite-span motion case."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DICT = ROOT / "cases" / "motion" / "dynamicMeshDict"
sys.path.insert(0, str(ROOT / "scripts"))
from wing_geom import MASS, MID_Y  # noqa: E402


def replace_once(text: str, pattern: str, repl: str) -> str:
    new, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        raise SystemExit(f"could not update {pattern}")
    return new


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mass", type=float, required=True)
    parser.add_argument("--com-x", type=float, default=0.25)
    parser.add_argument("--com-z", type=float, default=0.16)
    args = parser.parse_args()
    if args.mass <= 0:
        raise SystemExit("mass must be positive")

    scale = args.mass / MASS
    inertia = (
        f"({0.0120 * scale:.6g} 0 0 {0.0804 * scale:.6g} 0 {0.0804 * scale:.6g})"
    )
    text = DICT.read_text()
    text = replace_once(text, r"mass\s+[0-9.eE+-]+;", f"mass            {args.mass:.6g};")
    text = replace_once(text, r"inertia\s+\([^)]+\);", f"inertia         {inertia};")
    text = replace_once(
        text,
        r"transform\s+\(1 0 0 0 1 0 0 0 1\)\s+\([^)]+\);",
        f"transform       (1 0 0 0 1 0 0 0 1) ({args.com_x:.6g} {MID_Y:.6g} {args.com_z:.6g});",
    )
    DICT.write_text(text)
    print(
        f"mass={args.mass:.6g} kg, inertia={inertia}, "
        f"CoM=({args.com_x:.6g} {MID_Y:.6g} {args.com_z:.6g})"
    )


if __name__ == "__main__":
    main()

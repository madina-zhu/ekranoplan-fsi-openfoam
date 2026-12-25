#!/usr/bin/env python3
"""Average wing forces and plot Cl(h/c) from postProcessing output."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RHO = 1.225
U_INF = 20.578  # 40 kn
CHORD = 1.0
SPAN = 1.20
AREF = CHORD * SPAN
Q = 0.5 * RHO * U_INF * U_INF


def read_force_file(path: Path) -> np.ndarray:
    rows = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cleaned = line.replace("(", " ").replace(")", " ")
        parts = cleaned.split()
        if len(parts) < 4:
            continue
        rows.append((float(parts[0]), float(parts[1]), float(parts[2]), float(parts[3])))
    if not rows:
        raise SystemExit(f"no force samples in {path}")
    return np.array(rows)


def latest_forces(case: Path) -> Path:
    files = sorted(case.glob("postProcessing/forces/*/forces.dat"))
    if not files:
        files = sorted(case.glob("postProcessing/forces/*/force.dat"))
    if not files:
        raise SystemExit(f"no forces.dat under {case}/postProcessing")
    return files[-1]


def summarise(path: Path, tail: float) -> dict[str, float]:
    data = read_force_file(path)
    n0 = int((1.0 - tail) * len(data))
    sample = data[n0:]
    fx, fy, fz = sample[:, 1].mean(), sample[:, 2].mean(), sample[:, 3].mean()
    return {
        "t_end": float(data[-1, 0]),
        "Fx": float(fx),
        "Fy": float(fy),
        "Fz": float(fz),
        "Cd": float(fx / (Q * AREF)),
        "Cl": float(fz / (Q * AREF)),
        "n": float(len(sample)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="+", type=Path, help="case directories or forces.dat files")
    parser.add_argument("--tail", type=float, default=0.3, help="fraction of the record used for averaging")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "Cl_vs_hc.png")
    args = parser.parse_args()

    records = []
    for item in args.cases:
        force_path = item if item.is_file() else latest_forces(item)
        stats = summarise(force_path, args.tail)
        height = None
        marker = item / "constant" / "caseHeight" if item.is_dir() else None
        if marker and marker.exists():
            height = float(marker.read_text().strip())
        records.append((height, force_path, stats))
        h_txt = f"{height:.3f}" if height is not None else "?"
        print(
            f"h={h_txt}  t={stats['t_end']:.3f}s  "
            f"Fx={stats['Fx']:.4f} N  Fy={stats['Fy']:.4f} N  Fz={stats['Fz']:.4f} N  "
            f"Cl={stats['Cl']:.4f}  Cd={stats['Cd']:.4f}  n={int(stats['n'])}  "
            f"file={force_path}"
        )

    usable = [(h, s) for h, _p, s in records if h is not None]
    if len(usable) >= 2:
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            print("matplotlib is not installed; skip the plot")
            return
        usable.sort()
        hc = [h / CHORD for h, _s in usable]
        cl = [s["Cl"] for _h, s in usable]
        args.out.parent.mkdir(parents=True, exist_ok=True)
        plt.figure(figsize=(7, 4.5))
        plt.plot(hc, cl, "o-")
        plt.xlabel("h/c")
        plt.ylabel("Cl")
        plt.title("Wing lift coefficient versus clearance")
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(args.out, dpi=140)
        print(f"wrote {args.out}")


if __name__ == "__main__":
    main()

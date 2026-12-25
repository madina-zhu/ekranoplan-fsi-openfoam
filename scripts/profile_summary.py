#!/usr/bin/env python3
"""One summary line per profiling run: cost per step, cost per simulated time, end state."""

import re
import sys
from pathlib import Path

COLS = "variant s/step dt_mean s/1ms pcorr/st p_rgh/st steps cont_local t_end Fz_end uz_end pitch_rate"


def summarize(case: Path) -> str:
    txt = (case / "log.foamRun").read_text(errors="replace")
    ex = [float(x) for x in re.findall(r"ExecutionTime = ([\d.eE+-]+) s", txt)]
    dts = [float(x) for x in re.findall(r"\ndeltaT = ([\d.eE+-]+)", txt)]
    steps = re.split(r"\nTime = ", txt)[1:]
    skip = 3
    n = len(ex)
    per = (ex[-1] - ex[skip]) / (n - 1 - skip) if n > skip + 2 else float("nan")
    dt = sum(dts[skip:]) / max(len(dts[skip:]), 1) if dts else float("nan")
    body = steps[skip:] if len(steps) > skip else steps

    def its(pat: str) -> float:
        tot = sum(int(m) for s in body for m in re.findall(pat + r".*No Iterations (\d+)", s))
        return tot / max(len(body), 1)

    cl = re.findall(r"sum local = ([\d.eE+-]+)", txt)
    cont = max(float(c) for c in cl[-20:]) if cl else float("nan")
    times = re.findall(r"\nTime = ([\d.eE+-]+)s", txt)
    t_end = float(times[-1]) if times else float("nan")
    lin = re.findall(r"Linear velocity: \(\S+ \S+ (\S+)\)", txt)
    ang = re.findall(r"Angular velocity: \(\S+ (\S+) \S+\)", txt)
    uz = float(lin[-1]) if lin else float("nan")
    wy = float(ang[-1]) if ang else float("nan")

    fz = float("nan")
    for f in sorted(case.glob("postProcessing/forces/*/forces.dat")):
        last = [l for l in f.read_text().splitlines() if l and not l.startswith("#")][-1]
        nums = [float(v) for v in re.findall(r"[-+]?\d\.\d+e[-+]\d+", last)]
        if len(nums) >= 6:
            fz = nums[2] + nums[5]
    s_per_ms = per / dt * 1e-3 if dt == dt and dt > 0 else float("nan")
    return (
        f"{case.name:<12} {per:6.2f} {dt:9.3e} {s_per_ms:7.1f} {its('Solving for pcorr'):6.1f} "
        f"{its('Solving for p_rgh'):6.1f} {n:5d} {cont:10.3e} {t_end:9.6f} {fz:8.4f} {uz:9.5f} {wy:9.5f}"
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["--header"]:
        print(COLS)
    else:
        for arg in sys.argv[1:]:
            print(summarize(Path(arg)))

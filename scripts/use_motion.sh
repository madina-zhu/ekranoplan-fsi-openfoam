#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

cp cases/motion/dynamicMeshDict constant/dynamicMeshDict
cp cases/motion/pointDisplacement 0/pointDisplacement

python3 - << 'PY'
from pathlib import Path

u = Path("0/U")
text = u.read_text()
if "movingWallVelocity" not in text:
    text = text.replace(
"""    wing
    {
        type            noSlip;
    }""",
"""    wing
    {
        type            movingWallVelocity;
        value           uniform (0 0 0);
    }""",
    )
u.write_text(text)

sol = Path("system/fvSolution")
text = sol.read_text()
if "moveMeshOuterCorrectors" not in text:
    text = text.replace(
        "    correctPhi          yes;",
        "    correctPhi          yes;\n    moveMeshOuterCorrectors yes;",
    )
    sol.write_text(text)
print("motion mode: heave + pitch")
PY

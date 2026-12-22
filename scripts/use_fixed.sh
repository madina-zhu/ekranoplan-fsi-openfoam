#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

cat > constant/dynamicMeshDict << 'EOF'
FoamFile
{
    format      ascii;
    class       dictionary;
    location    "constant";
    object      dynamicMeshDict;
}

dynamicFvMesh   staticFvMesh;
EOF

rm -f 0/pointDisplacement

python3 - << 'PY'
from pathlib import Path

u = Path("0/U")
text = u.read_text()
text = text.replace(
"""    wing
    {
        type            movingWallVelocity;
        value           uniform (0 0 0);
    }""",
"""    wing
    {
        type            noSlip;
    }""",
)
u.write_text(text)

sol = Path("system/fvSolution")
text = sol.read_text().replace("    moveMeshOuterCorrectors yes;\n", "")
sol.write_text(text)
print("fixed wing mode")
PY

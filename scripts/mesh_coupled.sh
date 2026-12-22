#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 scripts/make_wing_stl.py --height 0.20 --ymin 0.08 --ymax 0.52 \
    --output cases/coupled/constant/geometry/wing.stl
CASE_DIR=cases/coupled exec "$ROOT/scripts/of12" ./Allmesh

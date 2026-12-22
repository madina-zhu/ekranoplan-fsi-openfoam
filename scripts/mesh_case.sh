#!/bin/sh
# Prepare geometry on the host, then mesh with OpenFOAM 12 in Docker.
set -eu
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
HEIGHT="${1:-0.10}"
cd "$ROOT"
python3 scripts/prepare_case.py --height "$HEIGHT"
exec "$ROOT/scripts/of12" ./Allmesh

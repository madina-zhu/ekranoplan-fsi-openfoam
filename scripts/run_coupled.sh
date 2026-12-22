#!/bin/sh
# Coupled run needs a non-root user: the image refuses coded functionObjects as root.
set -eu
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
IMAGE="${OPENFOAM_IMAGE:-microfluidica/openfoam:12}"

exec docker run --rm \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -v "$ROOT:/case" \
    -w /case/cases/coupled \
    "$IMAGE" \
    bash -lc "source /opt/openfoam12/etc/bashrc && setFields && foamRun"

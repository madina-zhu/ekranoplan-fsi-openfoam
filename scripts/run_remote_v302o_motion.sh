#!/usr/bin/env bash
# Пункт 1 на удалённой машине: motion-disk, затем motion-nodisk.
# Экран может гаснуть; сон и закрытие крышки удерживаются, пока идёт расчёт.
set -uo pipefail

ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
cd "$ROOT"

IMAGE="${OPENFOAM_IMAGE:-microfluidica/openfoam:12}"
# i5-12450H: 8 физических ядер, 12 потоков. MPI по числу ядер.
NP="${NP:-8}"
CPUS="${CPUS:-10}"
UIDGID="$(id -u):$(id -g)"
STATUS="$ROOT/status.txt"
LIMIT_SEC="${LIMIT_SEC:-$((36*3600))}"
DEADLINE=$(( $(date +%s) + LIMIT_SEC ))

status() { echo "$*" >> "$STATUS"; }

dock() {
    local dir="$1"; shift
    docker run --rm --user "$UIDGID" -e HOME=/tmp --name of12_v302o_motion --cpus "$CPUS" \
        -v "$ROOT:/case" -w "/case/${dir}" "$IMAGE" \
        bash -lc "source /opt/openfoam12/etc/bashrc && $*"
}

stop_container() {
    docker stop of12_v302o_motion >/dev/null 2>&1 || true
}
trap stop_container EXIT

: > "$STATUS"
status "START $(date '+%Y-%m-%d %H:%M:%S') np=${NP} cpus=${CPUS} limit_h=$((LIMIT_SEC/3600))"

for v in motion-disk motion-nodisk; do
    d="$v"
    status "CASE ${v} prep $(date '+%H:%M:%S')"
    rm -rf "$d"/processor* "$d"/processors* "$d/postProcessing" "$d/dynamicCode" "$d"/log.*
    find "$d" -maxdepth 1 -type d -regex '.*/[0-9].*' ! -name 2 -exec rm -rf {} +

    sed -i "s/^numberOfSubdomains .*/numberOfSubdomains ${NP};/" "$d/system/decomposeParDict"

    if ! dock "$d" "decomposePar -force -time 2 > log.decomposePar 2>&1"; then
        status "FAIL ${v} prep"
        continue
    fi

    status "CASE ${v} solve $(date '+%H:%M:%S')"
    left=$(( DEADLINE - $(date +%s) ))
    if [ "$left" -le 60 ]; then
        status "STOP ${v} time limit $(date '+%H:%M:%S')"
        exit 0
    fi
    set +e
    timeout --signal=TERM --kill-after=60 "$left" \
        docker run --rm --user "$UIDGID" -e HOME=/tmp --name of12_v302o_motion --cpus "$CPUS" \
        -v "$ROOT:/case" -w "/case/${d}" "$IMAGE" \
        bash -lc "source /opt/openfoam12/etc/bashrc && mpirun -np ${NP} foamRun -parallel > log.foamRun 2>&1"
    rc=$?
    set -e
    if [ "$rc" -eq 0 ]; then
        status "DONE ${v} $(date '+%H:%M:%S')"
    elif [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then
        stop_container
        status "STOP ${v} time limit $(date '+%H:%M:%S')"
        exit 0
    else
        status "FAIL ${v} solve $(date '+%H:%M:%S')"
    fi
done

status "ALL_DONE $(date '+%Y-%m-%d %H:%M:%S')"

#!/usr/bin/env bash
# Локальный расчёт cases/v3.02o (сетка 824k): сначала disk, потом nodisk.
# Docker ограничен по ядрам, часть ядер остаётся macOS и VPN.
#
#   nohup ./scripts/run_local_v302o.sh > cases/v3.02o/runner.log 2>&1 &
#
# CASES   какие варианты считать (по умолчанию "disk nodisk")
# RESUME=1 дождаться уже идущего контейнера, отметить его итог и продолжить с CASES
# NP    число MPI-процессов (по умолчанию 6)
# CPUS  жёсткий лимит ядер для контейнера (по умолчанию 10 из 12)
set -uo pipefail

ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

IMAGE="${OPENFOAM_IMAGE:-microfluidica/openfoam:12}"
NP="${NP:-6}"
CPUS="${CPUS:-10}"
BASE="${BASE:-cases/v3.02o}"
STATUS="$BASE/status.txt"

CASES="${CASES:-disk nodisk}"

# Без этого Mac засыпает при погасшем экране и расчёт стоит.
caffeinate -ims -w $$ &

status() { echo "$*" >> "$STATUS"; }

dock() {
    local dir="$1"; shift
    docker run --rm --name of12_v302o --cpus "$CPUS" \
        -v "$ROOT:/case" -w "/case/${dir}" "$IMAGE" \
        bash -lc "source /opt/openfoam12/etc/bashrc && $*"
}

if [ "${RESUME:-0}" = 1 ] && docker ps -q --filter name=of12_v302o | grep -q .; then
    status "RESUME wait running container $(date '+%H:%M:%S')"
    docker wait of12_v302o > /dev/null
    v="$(awk '$1=="CASE"{v=$2} END{print v}' "$STATUS")"
    if tail -n 5 "$BASE/$v/log.foamRun" | grep -q '^End'; then
        status "DONE ${v} $(date '+%H:%M:%S')"
    else
        status "FAIL ${v} solve $(date '+%H:%M:%S')"
    fi
else
    : > "$STATUS"
    status "START $(date '+%Y-%m-%d %H:%M:%S') np=${NP} cpus=${CPUS}"
fi

for v in $CASES; do
    d="$BASE/$v"
    status "CASE ${v} prep $(date '+%H:%M:%S')"
    rm -rf "$d"/processor* "$d/postProcessing" "$d"/log.* "$d"/[1-9]* "$d"/0.[0-9]*

    sed -i '' "s/^numberOfSubdomains .*/numberOfSubdomains ${NP};/" "$d/system/decomposeParDict"

    prep="renumberMesh -overwrite > log.renumberMesh 2>&1"
    [ -f "$d/system/topoSetDict" ] && prep+=" && topoSet > log.topoSet 2>&1"
    prep+=" && setFields > log.setFields 2>&1 && decomposePar -force > log.decomposePar 2>&1"

    if ! dock "$d" "$prep"; then
        status "FAIL ${v} prep"
        continue
    fi

    status "CASE ${v} solve $(date '+%H:%M:%S')"
    if dock "$d" "mpirun -np ${NP} foamRun -parallel > log.foamRun 2>&1"; then
        status "DONE ${v} $(date '+%H:%M:%S')"
    else
        status "FAIL ${v} solve $(date '+%H:%M:%S')"
    fi
done

status "ALL_DONE $(date '+%Y-%m-%d %H:%M:%S')"

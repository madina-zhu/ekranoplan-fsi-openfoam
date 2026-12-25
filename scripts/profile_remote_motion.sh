#!/usr/bin/env bash
# Профилирование шага motion-расчёта на удалённой машине.
# Каждый вариант стартует с одного и того же состояния motion-disk (t = 2),
# считает STEPS шагов и меняет ровно одну настройку относительно base.
#
#   nohup ./profile_remote_motion.sh base static noMoveOuter > prof.log 2>&1 &
#
# Итог: ~/gev-prof/summary.txt (секунды на шаг, итерации pcorr/p_rgh, непрерывность).
set -uo pipefail

SRC="${SRC:-$HOME/gev-v3.02o/motion-disk}"
OUT="${OUT:-$HOME/gev-prof}"
IMAGE="${OPENFOAM_IMAGE:-microfluidica/openfoam:12}"
NP="${NP:-8}"
CPUS="${CPUS:-10}"
STEPS="${STEPS:-25}"
DT0="${DT0:-0.000267}"
UIDGID="$(id -u):$(id -g)"
SUMMARY="$OUT/summary2.txt"

mkdir -p "$OUT"
[ -f "$SUMMARY" ] || python3 "$(dirname "$0")/profile_summary.py" --header > "$SUMMARY"

dock() {
    local dir="$1"; shift
    docker run --rm --user "$UIDGID" -e HOME=/tmp --name of12_prof --cpus "$CPUS" \
        -v "$dir:/case" -w /case "$IMAGE" \
        bash -lc "source /opt/openfoam12/etc/bashrc && $*"
}

fd() { echo "foamDictionary $1 -entry '$2' -set '$3' > /dev/null"; }
subcycles() { echo "sed -i 's/nAlphaSubCycles *1;/nAlphaSubCycles $1;/' system/fvSolution"; }
pcorr_tol() { echo "sed -i 's/tolerance *1e-5;/tolerance $1;/' system/fvSolution"; }

variant_edits() {
    case "$1" in
        base)        echo "true" ;;
        static)      echo "rm -f constant/dynamicMeshDict && sed -i '/orientDisk/d' system/controlDict" ;;
        noMoveOuter) fd system/fvSolution PIMPLE/moveMeshOuterCorrectors no ;;
        noCorrPhi)   fd system/fvSolution PIMPLE/correctPhi no ;;
        nonOrth0)    fd system/fvSolution PIMPLE/nNonOrthogonalCorrectors 0 ;;
        outer1)      fd system/fvSolution PIMPLE/nOuterCorrectors 1 ;;
        pcorrLoose)  pcorr_tol 1e-3 ;;
        np6)         echo "true" ;;
        np10)        echo "true" ;;
        fast)        echo "$(fd system/fvSolution PIMPLE/moveMeshOuterCorrectors no) && $(fd system/fvSolution PIMPLE/nNonOrthogonalCorrectors 0) && $(pcorr_tol 1e-3)" ;;
        combo)       echo "$(fd system/fvSolution PIMPLE/moveMeshOuterCorrectors no) && $(fd system/fvSolution PIMPLE/correctPhi no) && $(fd system/fvSolution PIMPLE/nNonOrthogonalCorrectors 0)" ;;
        combo1)      echo "$(variant_edits combo) && $(fd system/fvSolution PIMPLE/nOuterCorrectors 1)" ;;
        comboCo3)    echo "$(variant_edits combo) && $(fd system/controlDict maxCo 3) && $(fd system/controlDict maxAlphaCo 1) && $(subcycles 2)" ;;
        comboCo5)    echo "$(variant_edits combo) && $(fd system/controlDict maxCo 5) && $(fd system/controlDict maxAlphaCo 1.5) && $(subcycles 3)" ;;
        heavy)       echo "$(variant_edits combo1) && sed -i 's/^\( *mass *\).*;/\11e6;/; s/^\( *inertia *\).*;/\1(12500 0 0 83750 0 83750);/' constant/dynamicMeshDict" ;;
        static1)     echo "$(variant_edits combo1) && $(variant_edits static)" ;;
        zeroMotion)  echo "$(variant_edits combo1) && sed -i '/orientDisk/d' system/controlDict && printf 'FoamFile { format ascii; class dictionary; object dynamicMeshDict; }\\nmover { type motionSolver; libs (\\\"libfvMotionSolvers.so\\\"); motionSolver solidBody; select all; solidBodyMotionFunction linearMotion; velocity (0 0 0); }\\n' > constant/dynamicMeshDict" ;;
        *)           return 1 ;;
    esac
}

for v in "$@"; do
    d="$OUT/$v"
    rm -rf "$d"
    mkdir -p "$d"
    cp -a "$SRC/2" "$SRC/constant" "$SRC/system" "$d/"
    [ -d "$SRC/dynamicCode" ] && cp -a "$SRC/dynamicCode" "$d/"

    np="$NP"
    case "$v" in np6) np=6 ;; np10) np=10 ;; esac
    if [ "$np" = "$NP" ]; then
        cp -a "$SRC/processors$NP" "$d/"
    fi

    edits="$(variant_edits "$v")" || { echo "unknown variant $v"; continue; }
    end=$(python3 -c "print(round(2 + $STEPS*$DT0, 6))")
    prep="$edits && $(fd system/controlDict endTime "$end") && $(fd system/controlDict writeInterval 100)"
    if [ "$np" != "$NP" ]; then
        prep+=" && sed -i 's/^numberOfSubdomains .*/numberOfSubdomains $np;/' system/decomposeParDict && decomposePar -force -time 2 > log.decomposePar 2>&1"
    fi

    echo "== $v prep $(date '+%H:%M:%S')"
    if ! dock "$d" "$prep"; then
        echo "FAIL $v prep"; continue
    fi
    echo "== $v solve $(date '+%H:%M:%S')"
    dock "$d" "mpirun -np $np foamRun -parallel > log.foamRun 2>&1" || echo "FAIL $v solve"

    python3 "$(dirname "$0")/profile_summary.py" "$d" >> "$SUMMARY"
    tail -n 1 "$SUMMARY"
    rm -rf "$d"/processors*
done
echo "ALL_DONE $(date '+%H:%M:%S')"

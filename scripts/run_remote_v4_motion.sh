#!/usr/bin/env bash
# v4, 40 уз: motion-disk и motion-nodisk одновременно на .90 (по 4 MPI и 5 ядер на кейс).
# Положить в ~/gev-v4, запускать: nohup ./run_remote_v4_motion.sh > runner-motion.log 2>&1 &
set -uo pipefail
cd "$(dirname "$0")"
IMAGE=microfluidica/openfoam:12
UG="$(id -u):$(id -g)"
ST=motion-status.txt
NP=${NP:-4}
CPUS=${CPUS:-5}

dock() { # имя каталог команда
    docker run --rm --user "$UG" -e HOME=/tmp --name "$1" --cpus "$CPUS" \
        -v "$PWD/$2:/case" -w /case "$IMAGE" bash -lc "source /opt/openfoam12/etc/bashrc && $3"
}

st() { echo "$* $(date +%T)" >> "$ST"; }
: > "$ST"; st "START np=$NP cpus=$CPUS"

# motion-nodisk: поля и сетка из статики nodisk на 0.3 с
if [ ! -d motion-nodisk/0.3 ]; then
    st "PREP nodisk"
    dock of12_prep nodisk "reconstructPar -time 0.3 > log.reconstructPar 2>&1" || { st "FAIL prep nodisk"; exit 1; }
    rm -rf motion-nodisk/constant/polyMesh motion-nodisk/0.3
    cp -a nodisk/constant/polyMesh motion-nodisk/constant/
    cp -a nodisk/0.3 motion-nodisk/0.3
    rm -f motion-nodisk/0.3/yPlus
    cp motion-disk/0.3/pointDisplacement motion-nodisk/0.3/pointDisplacement
    dock of12_prep motion-nodisk "changeDictionary -time 0.3 > log.changeDictionary 2>&1" || { st "FAIL prep nodisk cd"; exit 1; }
fi

run_case() {
    local v=$1
    rm -rf "$v"/processor* "$v/postProcessing" "$v/dynamicCode" "$v"/log.foamRun "$v"/log.decomposePar
    sed -i "s/^numberOfSubdomains .*/numberOfSubdomains $NP;/" "$v/system/decomposeParDict"
    st "CASE $v solve"
    if dock "of12_$v" "$v" "decomposePar -force -time 0.3 > log.decomposePar 2>&1 && mpirun -np $NP foamRun -parallel > log.foamRun 2>&1"; then
        st "DONE $v"
    else
        st "FAIL $v"
    fi
}

run_case motion-disk &
run_case motion-nodisk &
wait
st "ALL_DONE"

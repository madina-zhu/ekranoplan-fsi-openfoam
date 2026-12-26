#!/usr/bin/env bash
# v5: motion-disk и motion-nodisk одновременно на .90, с силой хвоста.
# Кладётся в ~/gev-v5. Запуск: nohup ./run_remote_v5_motion.sh > runner-motion.log 2>&1 &
set -uo pipefail
cd "$(dirname "$0")"
IMAGE=microfluidica/openfoam:12
UG="$(id -u):$(id -g)"
ST=motion-status.txt
NP=${NP:-4}
CPUS=${CPUS:-5}

dock() {
    docker run --rm --user "$UG" -e HOME=/tmp --name "$1" --cpus "$CPUS" \
        -e LD_LIBRARY_PATH="$PWD/tailPitchForce" \
        -v "$PWD:/case" -w "/case/$2" "$IMAGE" \
        bash -lc "source /opt/openfoam12/etc/bashrc && export LD_LIBRARY_PATH=/case/tailPitchForce:\$LD_LIBRARY_PATH && $3"
}

st() { echo "$* $(date +%T)" >> "$ST"; }
: > "$ST"; st "START np=$NP cpus=$CPUS"

st "BUILD tailPitchForce"
dock of12_build tailPitchForce "wmake libso > log.wmake 2>&1" || { st "FAIL build"; exit 1; }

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
    rm -rf "$v"/processor* "$v/postProcessing" "$v/dynamicCode" "$v"/log.foamRun "$v"/log.decomposePar "$v"/tailPitchForce.dat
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

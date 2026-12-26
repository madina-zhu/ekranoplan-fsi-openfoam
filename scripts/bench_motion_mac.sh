#!/usr/bin/env bash
# Чистый замер шага motion-disk (v4, 40 уз) на Mac: 6 MPI, 40 шагов от t = 0.3.
# Запускать, когда на Mac нет видео и лишних вкладок. Итог выводится в терминал.
set -uo pipefail

ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
OUT="cases/v4/bench-motion"
STEPS="${STEPS:-40}"

echo "Замер шага motion-disk на Mac. Не запускайте видео и тяжёлые вкладки до сообщения ГОТОВО."
echo "Нагрузка до старта: $(uptime | sed 's/.*load averages*: //')"
caffeinate -ims -w $$ &

dock() {
    docker run --rm --user 501:20 -e HOME=/tmp --name of12_v4_bench --cpus 10 \
        -v "$ROOT:/case" -w "/case/$1" microfluidica/openfoam:12 \
        bash -lc "source /opt/openfoam12/etc/bashrc && $2"
}

rm -rf "$OUT"; mkdir -p "$OUT"
cp -a cases/v4/motion-disk/{0.3,constant,system} "$OUT/"
sed -i '' "s/^endTime .*/endTime         $(python3 -c "print(round(0.3+$STEPS*8.42e-5,6))");/; s/^writeInterval .*/writeInterval   10;/" "$OUT/system/controlDict"

echo "Расчёт: $(date +%T)"
dock "$OUT" "decomposePar -force -time 0.3 > log.decomposePar 2>&1 && mpirun -np 6 foamRun -parallel > log.foamRun 2>&1" > /dev/null 2>&1
echo "Нагрузка после: $(uptime | sed 's/.*load averages*: //')"

python3 - "$OUT/log.foamRun" <<'EOF'
import re, sys, statistics as st
t = open(sys.argv[1]).read()
ex = [float(x) for x in re.findall(r"ExecutionTime = ([\d.]+) s", t)]
d = [b - a for a, b in zip(ex, ex[1:])][3:]
if len(d) < 5:
    print("слишком мало шагов, замер не удался"); sys.exit(1)
print(f"шагов: {len(d)}  среднее {st.mean(d):.2f} с  медиана {st.median(d):.2f} с  мин {min(d):.2f}  макс {max(d):.2f}")
n = 0.5 / 8.42e-5
print(f"на 0.5 с движения (~{n:.0f} шагов): {n*st.median(d)/3600:.1f} ч по медиане, {n*st.mean(d)/3600:.1f} ч по среднему")
EOF
cp "$OUT/log.foamRun" cases/v4/profiling/bench-motion-mac-clean.log
rm -rf "$OUT"
echo
echo "=== ГОТОВО $(date +%T) ==="

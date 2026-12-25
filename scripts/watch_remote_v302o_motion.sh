#!/usr/bin/env bash
# Прогресс пункта 1 на 192.168.0.90. Токены не тратятся.
#
#   ./scripts/watch_remote_v302o_motion.sh [секунды, по умолчанию 30]
set -uo pipefail

REMOTE="${REMOTE:-cfd@192.168.0.90}"
INTERVAL="${1:-30}"

echo "Мониторинг ${REMOTE}:~/gev-v3.02o каждые ${INTERVAL} с. Ctrl+C: выйти (расчёт продолжится)."
while true; do
    ssh -o BatchMode=yes -o ConnectTimeout=8 "$REMOTE" 'export LC_ALL=C; bash -s' << 'EOF' || echo "нет связи с 192.168.0.90"
status=$(tail -n 1 ~/gev-v3.02o/status.txt 2>/dev/null || echo "нет status.txt")
printf "[%s] %s\n" "$(date '+%H:%M:%S')" "$status"
for v in motion-disk motion-nodisk; do
    log=~/gev-v3.02o/$v/log.foamRun
    if [ ! -f "$log" ]; then
        printf "  %-12s ожидание\n" "$v"
        continue
    fi
    t=$(grep '^Time = ' "$log" | tail -n 1 | awk '{sub(/s$/,"",$3); print $3}')
    dt=$(grep '^deltaT = ' "$log" | tail -n 1 | awk '{print $3}')
    ex=$(grep '^ExecutionTime = ' "$log" | tail -n 1 | awk '{print $3}')
    z=$(grep 'Centre of rotation:' "$log" | tail -n 1 | awk '{gsub(/[()]/,""); print $NF}')
    end=$(awk '$1=="endTime"{gsub(";","",$2); print $2}' ~/gev-v3.02o/$v/system/controlDict)
    if [ -n "${t:-}" ] && [ -n "${ex:-}" ]; then
        pct=$(awk -v t="$t" -v e="$end" 'BEGIN{printf "%.1f", 100*(t-2)/(e-2)}')
        eta=$(awk -v t="$t" -v e="$end" -v x="$ex" 'BEGIN{if(t>2) printf "%d",(e-t)*x/(t-2); else print 0}')
        hms() { awk -v s="$1" 'BEGIN{s=int(s); printf "%d:%02d:%02d", s/3600,(s%3600)/60,s%60}'; }
        printf "  %-12s t=%s/%s (%s%%)  dt=%s  z=%s  счёт %s  осталось ~%s\n" \
            "$v" "$t" "$end" "$pct" "${dt:--}" "${z:--}" "$(hms "$ex")" "$(hms "$eta")"
    else
        printf "  %-12s старт\n" "$v"
    fi
done
load=$(docker stats --no-stream --format '{{.CPUPerc}} CPU, {{.MemUsage}}' of12_v302o_motion 2>/dev/null || true)
[ -n "$load" ] && echo "  docker: $load"
if grep -qE '^(ALL_DONE|STOP )' ~/gev-v3.02o/status.txt 2>/dev/null; then
    echo "Расчёт остановлен или завершён."
    exit 0
fi
EOF
    rc=$?
    if [ "$rc" -eq 0 ] && ssh -o BatchMode=yes -o ConnectTimeout=8 "$REMOTE" "grep -qE '^(ALL_DONE|STOP )' ~/gev-v3.02o/status.txt"; then
        break
    fi
    sleep "$INTERVAL"
done

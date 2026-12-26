#!/usr/bin/env bash
# Прогресс динамики v4 на 192.168.0.90. Токены не тратятся.
#
#   ./scripts/watch_remote_v4_motion.sh [секунды, по умолчанию 30]
set -uo pipefail

REMOTE="${REMOTE:-cfd@192.168.0.90}"
INTERVAL="${1:-30}"

echo "Мониторинг ${REMOTE}:~/gev-v4 каждые ${INTERVAL} с. Ctrl+C: выйти (расчёт продолжится)."
while true; do
    ssh -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=10 -o ServerAliveCountMax=3 "$REMOTE" 'export LC_ALL=C; bash -s' << 'EOF' || echo "нет связи или завис запрос к 192.168.0.90"
st=~/gev-v4/motion-status.txt
printf "[%s] %s\n" "$(date '+%H:%M:%S')" "$(tail -n 1 $st 2>/dev/null || echo 'нет motion-status.txt')"
for v in motion-disk motion-nodisk; do
    log=~/gev-v4/$v/log.foamRun
    if [ ! -f "$log" ]; then
        printf "  %-13s ожидание\n" "$v"; continue
    fi
    t=$(grep '^Time = ' "$log" | tail -n 1 | awk '{sub(/s$/,"",$3); print $3}')
    dt=$(grep '^deltaT = ' "$log" | tail -n 1 | awk '{print $3}')
    ex=$(grep '^ExecutionTime = ' "$log" | tail -n 1 | awk '{print $3}')
    z=$(grep 'Centre of rotation:' "$log" | tail -n 1 | awk '{gsub(/[()]/,""); print $NF}')
    th=$(grep 'Orientation:' "$log" | tail -n 1 | awk '{gsub(/[()]/,""); printf "%.2f", 57.2958*2*atan2($5,1)}')
    end=$(awk '$1=="endTime"{gsub(";","",$2); print $2}' ~/gev-v4/$v/system/controlDict)
    if [ -n "${t:-}" ] && [ -n "${ex:-}" ]; then
        pct=$(awk -v t="$t" -v e="$end" 'BEGIN{printf "%.1f", 100*(t-0.3)/(e-0.3)}')
        eta=$(awk -v t="$t" -v e="$end" -v x="$ex" 'BEGIN{if(t>0.3005) printf "%d",(e-t)*x/(t-0.3); else print 0}')
        hms() { awk -v s="$1" 'BEGIN{s=int(s); printf "%d:%02d:%02d", s/3600,(s%3600)/60,s%60}'; }
        # ETA по последним 60 шагам, счётчик ExecutionTime растёт монотонно
        rec=$(awk -v t="$t" -v e="$end" '/^Time = /{tt=$3; sub(/s$/,"",tt)} /^ExecutionTime = /{n++; T[n]=tt; X[n]=$3} END{
            if (n<60) {print "-"; exit}
            r=(X[n]-X[n-60])/(T[n]-T[n-60]); printf "%.0f %d", r, (e-T[n])*r}' "$log")
        rate=$(echo "$rec" | awk '{print $1}'); eta2=$(echo "$rec" | awk '{print $2}')
        warn=""
        if [ "$eta2" != "" ] && [ "$eta" -gt 0 ] && [ "$eta2" -gt $((eta*120/100)) ]; then
            warn="  <<< ВРЕМЯ РАСТЁТ: по последним 60 шагам осталось ~$(hms "$eta2")"
        fi
        printf "  %-13s t=%s/%s (%s%%)  dt=%s  z=%s  тангаж=%s°  счёт %s  осталось ~%s  (%s с/физ.с)%s\n" \
            "$v" "$t" "$end" "$pct" "${dt:--}" "${z:--}" "${th:--}" "$(hms "$ex")" "$(hms "$eta")" "$rate" "$warn"
    else
        printf "  %-13s старт\n" "$v"
    fi
done
for c in of12_motion-disk of12_motion-nodisk; do
    s=$(docker stats --no-stream --format '{{.Name}} {{.CPUPerc}}' "$c" 2>/dev/null)
    [ -n "$s" ] && printf "  %s\n" "$s"
done
if grep -q '^ALL_DONE' $st 2>/dev/null; then echo "=== ГОТОВО ==="; exit 10; fi
EOF
    rc=$?
    [ "$rc" -eq 10 ] && break
    sleep "$INTERVAL"
done

#!/usr/bin/env bash
# Показывает прогресс локального расчёта v3.02o каждые N секунд. Токены не тратятся.
#
#   ./scripts/watch_local_v302o.sh [секунды, по умолчанию 30]
set -uo pipefail

ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
INTERVAL="${1:-30}"
BASE="cases/v3.02o"

hms() { awk -v s="${1:-0}" 'BEGIN{s=int(s); printf "%d:%02d:%02d", s/3600, (s%3600)/60, s%60}'; }

show_case() {
    local v="$1"
    local log="$BASE/$v/log.foamRun" end coeff chunk t ex dt co cl cd eta pct
    if [ ! -f "$log" ]; then
        printf "  %-7s ожидание\n" "$v"
        return
    fi
    end="$(awk '$1=="endTime"{gsub(";","",$2); print $2}' "$BASE/$v/system/controlDict")"
    chunk="$(tail -n 300 "$log")"
    t="$(printf '%s\n' "$chunk" | grep '^Time = ' | tail -n 1 | awk '{sub(/s$/,"",$3); print $3}')"
    ex="$(printf '%s\n' "$chunk" | grep '^ExecutionTime = ' | tail -n 1 | awk '{print $3}')"
    dt="$(printf '%s\n' "$chunk" | grep '^deltaT = ' | tail -n 1 | awk '{print $3}')"
    co="$(printf '%s\n' "$chunk" | grep '^Courant Number' | tail -n 1 | awk '{print $6}')"
    coeff="$(ls "$BASE/$v"/postProcessing/forceCoeffs/*/forceCoeffs.dat 2>/dev/null | tail -n 1)"
    cl=""
    [ -n "$coeff" ] && cl="$(tail -n 1 "$coeff" | awk '{printf "Cl=%.4f Cd=%.4f", $4, $3}')"
    if [ -n "${t:-}" ] && [ -n "${ex:-}" ]; then
        pct="$(awk -v t="$t" -v e="$end" 'BEGIN{printf "%.1f", 100*t/e}')"
        eta="$(awk -v t="$t" -v e="$end" -v x="$ex" 'BEGIN{ if (t>0) printf "%d", (e-t)*x/t; else print 0 }')"
        printf "  %-7s t=%s/%s (%s%%)  dt=%s  Co=%s  счёт %s  осталось ~%s  %s\n" \
            "$v" "$t" "$end" "$pct" "${dt:--}" "${co:--}" "$(hms "$ex")" "$(hms "$eta")" "$cl"
    else
        printf "  %-7s старт\n" "$v"
    fi
}

echo "Мониторинг $BASE каждые ${INTERVAL} с. Ctrl+C: выйти (расчёт продолжится)."
while true; do
    line="$(tail -n 1 "$BASE/status.txt" 2>/dev/null || echo 'нет status.txt')"
    printf "[%s] %s\n" "$(date '+%H:%M:%S')" "$line"
    show_case disk
    show_case nodisk
    load="$(docker stats --no-stream --format '{{.CPUPerc}} CPU, {{.MemUsage}}' of12_v302o 2>/dev/null || true)"
    [ -n "$load" ] && echo "  docker: $load"
    if grep -q '^ALL_DONE' "$BASE/status.txt" 2>/dev/null; then
        echo "Оба прогона завершены."
        break
    fi
    sleep "$INTERVAL"
done

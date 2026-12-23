#!/usr/bin/env bash
# Останавливает локальный расчёт v3.02o.
pkill -f run_local_v302o.sh 2>/dev/null || true
docker stop of12_v302o 2>/dev/null || true
echo "Остановлено."

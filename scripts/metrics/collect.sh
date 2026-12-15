#!/usr/bin/env bash
# Metricas estaticas e de processo do Nexus (sem rede, sem Docker).
# Uso: scripts/metrics/collect.sh [pasta-de-saida]
# Padrao: docs/qa/relatorios/manutenibilidade/<data>-<commit>/
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT="${1:-docs/qa/relatorios/manutenibilidade/$(date +%F)-$(git rev-parse --short HEAD)}"
mkdir -p "$OUT"
python3 scripts/metrics/py_static.py backend "$OUT"
python3 scripts/metrics/py_dup.py backend "$OUT"
node scripts/metrics/ts_static.cjs frontend "$OUT"
python3 scripts/metrics/process.py . "$OUT"
echo "Resultados em $OUT"

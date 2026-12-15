#!/usr/bin/env bash
# Metricas estaticas e de processo do Nexus (sem rede, sem Docker).
# Uso: scripts/metrics/collect.sh [pasta-de-saida]
# Padrao: docs/qa/relatorios/manutenibilidade/<data>-<commit>/
# Cada etapa que falha e avisada e as outras continuam; o codigo de saida e 1
# se alguma falhou, para quem chama saber que a medicao esta incompleta.
set -uo pipefail
cd "$(dirname "$0")/../.."
OUT="${1:-docs/qa/relatorios/manutenibilidade/$(date +%F)-$(git rev-parse --short HEAD)}"
mkdir -p "$OUT"
falhas=()
etapa() {
  local nome="$1"; shift
  if ! "$@"; then
    echo "AVISO: etapa '$nome' falhou; a medicao em $OUT esta incompleta." >&2
    falhas+=("$nome")
  fi
}
etapa backend python3 scripts/metrics/py_static.py backend "$OUT"
etapa duplicacao python3 scripts/metrics/py_dup.py backend "$OUT"
etapa frontend node scripts/metrics/ts_static.cjs frontend "$OUT"
etapa processo python3 scripts/metrics/process.py . "$OUT"
echo "Resultados em $OUT"
if [ ${#falhas[@]} -gt 0 ]; then
  echo "Etapas com falha: ${falhas[*]}" >&2
  exit 1
fi

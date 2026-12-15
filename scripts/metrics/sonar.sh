#!/usr/bin/env bash
# Divida tecnica (SQALE) e duplicacao pelo SonarQube local (SPEC-020 RF-128, ADR 0016).
# Uso: SONAR_TOKEN=<token> scripts/metrics/sonar.sh <pasta-do-relatorio>
# No PowerShell: $env:SONAR_TOKEN = "<token>"; bash scripts/metrics/sonar.sh <pasta>
#
# Sobe o perfil "qualidade", espera o servidor, analisa backend e frontend, espera
# o processamento e grava as medidas em <pasta>/sonar.json. O token e criado uma
# vez na interface (http://127.0.0.1:9000 > My Account > Security), do tipo User
# Token: o Global Analysis Token roda o scanner, mas nao le /api/ce nem
# /api/measures (403). O token nunca vai
# para o git; este script nao le o .env.
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT="${1:?Informe a pasta do relatorio, ex.: docs/qa/relatorios/manutenibilidade/<data>-<commit>}"
: "${SONAR_TOKEN:?Exporte SONAR_TOKEN (token de analise do SonarQube local) antes de rodar}"
PORT="${SONARQUBE_PORT:-9000}"
API="http://127.0.0.1:${PORT}/api"
METRICS="sqale_index,sqale_debt_ratio,sqale_rating,duplicated_lines_density,duplicated_lines,code_smells,bugs,vulnerabilities,security_hotspots,ncloc,complexity,cognitive_complexity"
mkdir -p "$OUT"

esperar() {  # esperar <descricao> <segundos> <comando...>
  local desc="$1" limite="$2"; shift 2
  local t=0
  until "$@"; do
    t=$((t + 5))
    if [ "$t" -ge "$limite" ]; then
      echo "ERRO: $desc nao ficou pronto em ${limite}s. Veja: docker compose --profile qualidade logs sonarqube" >&2
      exit 1
    fi
    sleep 5
  done
}
token_le_api() {  # 0 se o token le a API do projeto; senao explica e sai
  local code
  code=$(curl -s -o /dev/null -w '%{http_code}' -u "${SONAR_TOKEN}:" "$API/ce/component?component=nexus")
  case "$code" in
    200) return 0 ;;
    401|403) echo "ERRO: o token nao le a API do SonarQube (HTTP $code). Gere um User Token em My Account > Security; o Global Analysis Token so roda o scanner." >&2; exit 1 ;;
    *) echo "ERRO: /api/ce/component respondeu HTTP $code." >&2; exit 1 ;;
  esac
}
servidor_pronto() { curl -s "$API/system/status" | grep -q '"status":"UP"'; }
fila_vazia() {
  local r
  r=$(curl -s -u "${SONAR_TOKEN}:" "$API/ce/component?component=nexus")
  echo "$r" | grep -q '"queue":\[\]' && ! echo "$r" | grep -q '"status":"IN_PROGRESS"'
}

echo "1/4 Subindo o SonarQube (perfil qualidade)..."
docker compose --profile qualidade up -d sonarqube
esperar "o SonarQube" 300 servidor_pronto

echo "2/4 Analisando backend e frontend..."
docker compose --profile qualidade run --rm sonar-scanner

echo "3/4 Esperando o processamento da analise..."
token_le_api
esperar "o processamento da analise" 300 fila_vazia
if curl -s -u "${SONAR_TOKEN}:" "$API/ce/component?component=nexus" | grep -q '"status":"FAILED"'; then
  echo "ERRO: a analise falhou no servidor. Veja Administration > Projects > Background Tasks." >&2
  exit 1
fi

echo "4/4 Gravando as medidas em $OUT/sonar.json..."
curl -s -u "${SONAR_TOKEN}:" "$API/measures/component?component=nexus&metricKeys=${METRICS}" > "$OUT/sonar.json"
if ! grep -q '"measures"' "$OUT/sonar.json"; then
  echo "ERRO: resposta sem medidas (token invalido ou projeto inexistente): $(head -c 200 "$OUT/sonar.json")" >&2
  exit 1
fi
echo "Pronto. sqale_index em minutos; sqale_rating 1=A a 5=E. Para desligar: docker compose --profile qualidade stop sonarqube"

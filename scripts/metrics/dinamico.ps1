# Medicao de manutenibilidade, parte dinamica no Docker (cobertura de ramos).
# Uso: powershell -ExecutionPolicy Bypass -File scripts\metrics\dinamico.ps1 [-Tag <pasta>]
#
# - Backend: coverage.py 7.6.10 com --branch sobre todo o src, na imagem do
#   backend (instalado so no container, como na V2 do run-all.sh).
# - Frontend: Vitest com @vitest/coverage-v8 na mesma versao do vitest,
#   num node:22 descartavel (node_modules do Windows nao e usado).
# Resultados em docs/qa/relatorios/manutenibilidade/<Tag>/dinamico/.
# ETAPA.txt mostra a etapa em curso; FIM.txt marca o fim.
param([string]$Tag = "")
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repo
if (-not $Tag) { $Tag = (Get-Date -Format "yyyy-MM-dd") + "-" + (git rev-parse --short HEAD) }
$out = "docs/qa/relatorios/manutenibilidade/$Tag/dinamico"
New-Item -ItemType Directory -Force $out | Out-Null
Remove-Item "$out/FIM.txt" -ErrorAction SilentlyContinue

Set-Content "$out/ETAPA.txt" "1/2 backend: coverage --branch (testes unitarios)"
docker compose run --rm --no-deps `
  -v ./backend/tests:/app/tests -v ./scripts:/scripts:ro -v ./docs:/docs:ro `
  -v "./${out}:/app/out" -e HF_HUB_OFFLINE=1 backend sh -c `
  'pip install --quiet --no-cache-dir "coverage==7.6.10" && python -m coverage run --branch --source=src -m unittest discover -s tests/unit && python -m coverage json -o /app/out/cobertura-backend.json && python -m coverage report --skip-empty > /app/out/cobertura-backend.txt' `
  *> "$out/backend.log"
Add-Content "$out/ETAPA.txt" "backend terminou com codigo $LASTEXITCODE"

Set-Content "$out/ETAPA.txt" "2/2 frontend: vitest --coverage"
docker run --rm -v "${repo}/frontend:/src:ro" -v "${repo}/${out}:/out" -w /work node:22 sh -c `
  'tar -C /src --exclude=./node_modules --exclude=./dist -cf - . | tar -xf - && npm ci --no-audit --no-fund && npm i --no-save --no-audit --no-fund @vitest/coverage-v8@$(node -p "require(''./node_modules/vitest/package.json'').version") && npx vitest run --coverage.enabled --coverage.provider=v8 --coverage.reporter=json-summary --coverage.reporter=text --coverage.reportsDirectory=/out/cobertura-frontend --coverage.include="src/**/*.ts" --coverage.exclude="src/**/*.spec.ts"' `
  *> "$out/frontend.log"
Add-Content "$out/ETAPA.txt" "frontend terminou com codigo $LASTEXITCODE"

Set-Content "$out/FIM.txt" (Get-Date -Format "yyyy-MM-dd HH:mm:ss")

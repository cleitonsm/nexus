# Validacao da SPEC-023 no Docker (hotspots do backend: portas, repositorios e funcoes).
#
# Roda, com a pilha ja no ar:
#   0. reconstroi e sobe backend e worker com o codigo da branch;
#   1. CT-185 e CT-187 testes unitarios do backend no container (dependencias reais);
#   2. CT-186 integracao dos repositorios e das rotas no PostgreSQL 16 real
#      (tests/integration: *_storage, *_api, api_routes, migrations,
#      consistency_check e chat_citations);
#   3. avaliacao dos tres conjuntos contra a linha de base (tolerancia 0,02), porque
#      a recuperacao estrutural e o resumidor foram reorganizados;
#   4. regressao da suite Playwright (frontend), que nao muda nesta SPEC.
# Grava um log por etapa e o resumo em docs/qa/relatorios/<data>-spec-023/.
# Uma etapa que falha nao interrompe as seguintes. No fim grava FIM.txt.
#
# Uso (na raiz do repositorio):
#   powershell -ExecutionPolicy Bypass -File scripts\validation\spec-023.ps1
#   ... -Skip build,unit,integration,eval,e2e  pula etapas
#   ... -Tag "-rodada2"                         grava em outra pasta
#   ... -Datasets nexus-docs                    avalia so os conjuntos indicados
param(
    [string[]]$Skip = @(),
    [string]$Tag = "",
    # Conjuntos da avaliacao; uma segunda rodada pode repetir so um.
    [string[]]$Datasets = @("nexus-docs", "nexus-docs-ampliado", "normativo-ficticio")
)
$ErrorActionPreference = "Continue"
# Com -File, "build,unit" chega como um texto so; separa nas virgulas.
$Skip = @($Skip | ForEach-Object { $_ -split "," } | Where-Object { $_ })
$Datasets = @($Datasets | ForEach-Object { $_ -split "," } | Where-Object { $_ })
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location (Join-Path $PSScriptRoot "..\..")
$root = (Get-Location).Path

$stamp = Get-Date -Format "yyyy-MM-dd"
$outRel = "docs/qa/relatorios/$stamp-spec-023$Tag"
$out = Join-Path $root $outRel
New-Item -ItemType Directory -Force -Path $out | Out-Null
Remove-Item -ErrorAction SilentlyContinue (Join-Path $out "FIM.txt")
$summary = New-Object System.Collections.Generic.List[string]
$failures = 0

function Invoke-Step([string]$name, [string]$log, [scriptblock]$command) {
    Write-Host "==> $name"
    "$name em andamento desde $(Get-Date -Format s)" | Out-File -Encoding utf8 (Join-Path $script:out "ETAPA.txt")
    $started = Get-Date
    $path = Join-Path $script:out $log
    $global:LASTEXITCODE = 0
    & $command *>&1 | ForEach-Object { "$_" } | Tee-Object -Variable captured | Out-Host
    $code = $LASTEXITCODE
    $captured | Out-File -Encoding utf8 $path
    $minutes = [math]::Round(((Get-Date) - $started).TotalMinutes, 1)
    $mark = if ($code -eq 0) { "OK" } else { "FALHA ($code)" }
    if ($code -ne 0) { $script:failures++ }
    $script:summary.Add("| $name | $mark | $minutes min | $log |")
}

$commit = (git rev-parse --short HEAD) 2>$null
$branch = (git rev-parse --abbrev-ref HEAD) 2>$null
"commit: $commit`nbranch: $branch`ndata: $(Get-Date -Format s)`n" | Out-File -Encoding utf8 (Join-Path $out "00-ambiente.txt")
docker compose ps *>&1 | Out-File -Append -Encoding utf8 (Join-Path $out "00-ambiente.txt")

# A porta do backend precisa estar livre, senao o container novo nao sobe
# e o resto da validacao roda contra o que estiver escutando ali.
$port = if ($env:BACKEND_PORT) { $env:BACKEND_PORT } else { "8000" }
$busy = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
    Where-Object { (Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName -notmatch "docker|com.docker|wslrelay|vpnkit" }
if ($busy) {
    $owner = Get-Process -Id $busy[0].OwningProcess -ErrorAction SilentlyContinue
    "porta $port ocupada por $($owner.ProcessName) (PID $($busy[0].OwningProcess)); feche esse processo e rode de novo" |
        Tee-Object -FilePath (Join-Path $out "00-porta-ocupada.txt") | Out-Host
    exit 1
}

if ($Skip -notcontains "build") {
    Invoke-Step "Reconstrucao de backend e worker" "00-build.log" {
        docker compose up -d --build --wait backend worker
    }
}

if ($Skip -notcontains "unit") {
    Invoke-Step "CT-185 e CT-187 testes unitarios do backend no container" "01-unitarios.log" {
        docker compose run --rm --no-deps -v ./backend/tests:/app/tests -v ./scripts:/app/scripts:ro backend sh -c "cd /app && python -m unittest discover -s tests/unit"
    }
}

if ($Skip -notcontains "integration") {
    $patterns = @("test_*_storage.py", "test_*_api.py", "test_api_routes.py", "test_migrations.py",
        "test_consistency_check.py", "test_chat_citations.py")
    foreach ($pattern in $patterns) {
        $name = $pattern -replace "[*.]", "" -replace "py$", ""
        Invoke-Step "CT-186 integracao $pattern no PostgreSQL 16" "02-integracao-$name.log" {
            docker compose run --rm -v ./backend/tests:/app/tests -v ./scripts:/app/scripts:ro backend sh -c "cd /app && python -m unittest discover -s tests/integration -p '$pattern' -v"
        }
    }
}

if ($Skip -notcontains "eval") {
    foreach ($dataset in $Datasets) {
        Invoke-Step "Avaliacao $dataset" "03-avaliacao-$dataset.log" {
            powershell -NoProfile -ExecutionPolicy Bypass -File scripts\eval.ps1 $dataset
        }
    }
}

if ($Skip -notcontains "e2e") {
    Push-Location frontend
    try {
        Invoke-Step "Regressao Playwright (suite completa)" "04-e2e.log" {
            npx playwright test --reporter=list
        }
    } finally {
        Pop-Location
    }
}

$lines = @(
    "# Validacao da SPEC-023 - $stamp",
    "",
    "Commit: $commit ($branch). Falhas: $failures.",
    "",
    "| Etapa | Resultado | Duracao | Log |",
    "|---|---|---|---|"
) + $summary
$lines | Out-File -Encoding utf8 (Join-Path $out "resumo.md")
$lines | Out-Host
"fim: $(Get-Date -Format s) falhas: $failures" | Out-File -Encoding utf8 (Join-Path $out "FIM.txt")
Remove-Item -ErrorAction SilentlyContinue (Join-Path $out "ETAPA.txt")
exit $failures

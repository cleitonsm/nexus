# Validacao da SPEC-021 no Docker (LangGraph atras de uma porta e chat decomposto).
#
# Roda, com a pilha ja no ar:
#   0. reconstroi e sobe backend e worker com o codigo da branch;
#   1. testes unitarios do backend no container (com o langgraph real instalado);
#   2. CT-167 e CT-169 a CT-171 com o adaptador LangGraph real
#      (tests/integration/test_langgraph_workflow_engine.py e test_chat_with_langgraph.py);
#   3. CT-174 avaliacao dos tres conjuntos, contra a linha de base (tolerancia 0,02);
#   4. regressao da suite Playwright (frontend), que nao muda nesta SPEC.
# O CT-175 (chat na tela, com resposta citada, sem evidencia e streaming) e manual:
# roteiro no LEIAME da validacao.
# Grava um log por etapa e o resumo em docs/qa/relatorios/<data>-spec-021/.
# Uma etapa que falha nao interrompe as seguintes. No fim grava FIM.txt.
#
# Uso (na raiz do repositorio):
#   powershell -ExecutionPolicy Bypass -File scripts\validation\spec-021.ps1
#   ... -Skip build,unit,langgraph,eval,e2e     pula etapas
#   ... -Tag "-rodada2"                         grava em outra pasta
#   ... -Datasets nexus-docs                    avalia so os conjuntos indicados
param(
    [string[]]$Skip = @(),
    [string]$Tag = "",
    # Conjuntos da avaliacao (CT-174); uma segunda rodada pode repetir so um.
    [string[]]$Datasets = @("nexus-docs", "nexus-docs-ampliado", "normativo-ficticio")
)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location (Join-Path $PSScriptRoot "..\..")
$root = (Get-Location).Path

$stamp = Get-Date -Format "yyyy-MM-dd"
$outRel = "docs/qa/relatorios/$stamp-spec-021$Tag"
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
    Invoke-Step "Testes unitarios do backend no container" "01-unitarios.log" {
        docker compose run --rm --no-deps -v ./backend/tests:/app/tests -v ./scripts:/app/scripts:ro backend sh -c "cd /app && python -m unittest discover -s tests/unit"
    }
}

if ($Skip -notcontains "langgraph") {
    Invoke-Step "CT-167 e CT-169 a CT-171 com o LangGraph real" "02-langgraph-real.log" {
        docker compose run --rm --no-deps -v ./backend/tests:/app/tests -v ./scripts:/app/scripts:ro backend sh -c "cd /app && python -m unittest discover -s tests/integration -p 'test_*langgraph*.py' -v"
    }
}

if ($Skip -notcontains "eval") {
    foreach ($dataset in $Datasets) {
        Invoke-Step "CT-174 avaliacao $dataset" "03-avaliacao-$dataset.log" {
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
    "# Validacao da SPEC-021 - $stamp",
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

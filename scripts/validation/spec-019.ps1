# Validacao da SPEC-019 no Docker (continuacao da SPEC-012: D11 a D13).
#
# Roda, com a pilha ja no ar:
#   0. reconstroi e sobe backend e worker com o codigo da branch;
#   1. testes unitarios do backend no container (CT-153 a CT-156 e os anteriores);
#   2. CT-158 avaliacao dos tres conjuntos (a avaliacao reindexa a propria base
#      quando o PIPELINE_VERSION muda).
# O CT-157 (Constituicao real) e manual, na tela do chat, depois de reindexar o
# assistente que tem a Constituicao.
# Grava um log por etapa e o resumo em docs/qa/relatorios/<data>-spec-019/.
# Uma etapa que falha nao interrompe as seguintes. No fim grava FIM.txt.
#
# Uso (na raiz do repositorio):
#   powershell -ExecutionPolicy Bypass -File scripts\validation\spec-019.ps1
#   ... -Skip build,unit,eval     pula etapas
#   ... -Tag "-rodada2"           grava em outra pasta
param(
    [string[]]$Skip = @(),
    # Sufixo da pasta de saida, para uma segunda rodada (ex.: -Tag "-rodada2").
    [string]$Tag = ""
)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location (Join-Path $PSScriptRoot "..\..")
$root = (Get-Location).Path

$stamp = Get-Date -Format "yyyy-MM-dd"
$outRel = "docs/qa/relatorios/$stamp-spec-019$Tag"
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
    # UTF-8: o Tee-Object do PowerShell 5.1 gravaria em UTF-16.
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

if ($Skip -notcontains "eval") {
    foreach ($dataset in @("nexus-docs", "nexus-docs-ampliado", "normativo-ficticio")) {
        Invoke-Step "CT-158 avaliacao $dataset" "02-avaliacao-$dataset.log" {
            powershell -NoProfile -ExecutionPolicy Bypass -File scripts\eval.ps1 $dataset
        }
    }
}

$lines = @(
    "# Validacao da SPEC-019 - $stamp",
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

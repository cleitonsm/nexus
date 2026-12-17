# Validacao de cada PR da SPEC-022 (store NgRx por fatia) na pilha Docker.
#
# Roda, com a pilha ja no ar:
#   0. reconstroi o container do frontend com o codigo da branch;
#   1. CT-176 a CT-178 e CT-181 testes Vitest (npm test);
#   2. CT-182 build de producao com strictTemplates (npm run build);
#   3. CT-179 e CT-180 metricas do frontend (ts_static.cjs);
#   4. CT-183 suite Playwright completa contra o container novo.
# Grava um log por etapa e o resumo em docs/qa/relatorios/<data>-spec-022<Tag>/.
# Uma etapa que falha nao interrompe as seguintes. No fim grava FIM.txt.
# O CT-184 (conferencia visual) e feito a mao depois.
#
# Uso (na raiz do repositorio):
#   powershell -ExecutionPolicy Bypass -File scripts\validation\spec-022.ps1 -Tag "-pr1"
#   ... -Skip build,unit,prod,metrics,e2e  pula etapas
param(
    [string[]]$Skip = @(),
    [string]$Tag = ""
)
$ErrorActionPreference = "Continue"
# Com -File, "build,unit" chega como um texto so; separa nas virgulas.
$Skip = @($Skip | ForEach-Object { $_ -split "," } | Where-Object { $_ })
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location (Join-Path $PSScriptRoot "..\..")
$root = (Get-Location).Path

$stamp = Get-Date -Format "yyyy-MM-dd"
$outRel = "docs/qa/relatorios/$stamp-spec-022$Tag"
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


if ($Skip -notcontains "build") {
    Invoke-Step "Reconstrucao do frontend" "00-build.log" {
        docker compose up -d --build --wait frontend
    }
}

Push-Location frontend
try {
    if ($Skip -notcontains "unit") {
        Invoke-Step "CT-176 a CT-178 e CT-181 testes Vitest" "01-vitest.log" { npm test }
    }
    if ($Skip -notcontains "prod") {
        Invoke-Step "CT-182 build de producao" "02-build-producao.log" { npm run build }
    }
    if ($Skip -notcontains "metrics") {
        Invoke-Step "CT-179 e CT-180 metricas do frontend" "03-metricas.log" {
            node ..\scripts\metrics\ts_static.cjs . (Join-Path $out "metricas")
        }
    }
    if ($Skip -notcontains "e2e") {
        Invoke-Step "CT-183 suite Playwright completa" "04-e2e.log" {
            npx playwright test --reporter=list
        }
    }
} finally {
    Pop-Location
}

$lines = @(
    "# Validacao da SPEC-022$Tag - $stamp",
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

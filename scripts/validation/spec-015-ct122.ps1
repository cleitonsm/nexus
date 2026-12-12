# Validacao do CT-122 da SPEC-015 (E2E da barra lateral recolhida) no Playwright.
#
# Roda, com a pilha ja no ar:
#   0. reconstroi e sobe o frontend com o codigo da branch;
#   1. garante o Chromium do Playwright (npx playwright install chromium);
#   2. CT-122: e2e/navigation.spec.ts (abre a barra pelo botao "Abrir barra lateral");
#   3. suite E2E inteira, para conferir que nada mais quebrou.
# Grava um log por etapa e o resumo em docs/qa/relatorios/<data>-spec-015/.
# Uma etapa que falha nao interrompe as seguintes. No fim grava FIM.txt.
#
# Uso (na raiz do repositorio):
#   powershell -ExecutionPolicy Bypass -File scripts\validation\spec-015-ct122.ps1
#   ... -Skip build,install,ct122,suite     pula etapas
#   ... -Tag "-rodada2"                     grava em outra pasta
# Atencao: a suite inteira regrava as capturas versionadas de docs/qa/relatorios/e2e/
# (access.spec.ts); restaure-as com git checkout se a rodada nao for de evidencia.
param(
    [string[]]$Skip = @(),
    # Sufixo da pasta de saida, para outra rodada (ex.: -Tag "-rodada2").
    [string]$Tag = ""
)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location (Join-Path $PSScriptRoot "..\..")
$root = (Get-Location).Path

$stamp = Get-Date -Format "yyyy-MM-dd"
$outRel = "docs/qa/relatorios/$stamp-spec-015$Tag"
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
    Invoke-Step "Reconstrucao do frontend" "00-build-frontend.log" {
        docker compose up -d --build --wait frontend
    }
}

Push-Location frontend
try {
    if ($Skip -notcontains "install") {
        Invoke-Step "Chromium do Playwright" "01-playwright-install.log" {
            npx playwright install chromium
        }
    }
    if ($Skip -notcontains "ct122") {
        Invoke-Step "CT-122 navigation.spec.ts" "02-ct122-navigation.log" {
            npx playwright test e2e/navigation.spec.ts --reporter=list
        }
    }
    if ($Skip -notcontains "suite") {
        Invoke-Step "Suite E2E inteira" "03-e2e-suite.log" {
            npx playwright test --reporter=list
        }
    }
} finally {
    Pop-Location
}

$lines = @(
    "# Validacao do CT-122 (SPEC-015) - $stamp",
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

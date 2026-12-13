# Pendencias da SPEC-018 (ressalva de 2026-11-04): nova medicao do RNF-40 com a D44
# e avaliacao de nao regressao do assistente piloto.
#
# Roda, com a pilha ja no ar e o codigo da main:
#   1. E2E na pilha real com o PDF ficticio extenso (RNF-40 e RNF-37);
#   2. tempos do resumo pela auditoria (summary_document.summarized), sem conteudo;
#   3. avaliacao do assistente piloto (scripts\eval.ps1 nexus-docs).
# Documento: so o ficticio de tmp\resumidor (scripts/gerar_documentos_resumidor.py).
# Grava um log por etapa em docs/qa/relatorios/<data>-spec-018/ e FIM.txt no fim.
#
# Uso (na raiz do repositorio):
#   powershell -ExecutionPolicy Bypass -File scripts\validation\spec-018-pendencias.ps1
#   ... -Skip e2e,audit,eval     pula etapas (passe um nome so por vez com -File)
#   ... -Tag "-rodada2"          grava em outra pasta
param(
    [string[]]$Skip = @(),
    [string]$Tag = "",
    [string]$File = "tmp\resumidor\extenso-ficticio.pdf"
)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location (Join-Path $PSScriptRoot "..\..")
$root = (Get-Location).Path

$stamp = Get-Date -Format "yyyy-MM-dd"
$outRel = "docs/qa/relatorios/$stamp-spec-018$Tag"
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
docker compose exec -T worker printenv SUMMARY_PARALLEL_CALLS *>&1 | ForEach-Object { "SUMMARY_PARALLEL_CALLS (worker): $_" } | Out-File -Append -Encoding utf8 (Join-Path $out "00-ambiente.txt")

$doc = Join-Path $root $File
if ($Skip -notcontains "e2e") {
    Push-Location frontend
    try {
        $env:E2E_SUMMARIZER_FILE = $doc
        Invoke-Step "RNF-40 e RNF-37 na pilha real" "01-e2e-real.log" {
            npx playwright test e2e/summarizer.spec.ts -g "real" --reporter=list
        }
    } finally {
        Remove-Item Env:\E2E_SUMMARIZER_FILE -ErrorAction SilentlyContinue
        Pop-Location
    }
}

if ($Skip -notcontains "audit") {
    $sql = "SELECT occurred_at, details->>'duration_ms' AS duration_ms, details->>'batches' AS batches, details->>'model' AS model, details->>'input_tokens' AS input_tokens, details->>'output_tokens' AS output_tokens FROM audit_events WHERE action = 'summary_document.summarized' ORDER BY occurred_at DESC LIMIT 5;"
    Invoke-Step "Tempos do resumo pela auditoria" "02-auditoria-resumo.log" {
        # SQL pela entrada padrao: o PowerShell 5.1 estraga aspas em argumentos de programas externos.
        $sql | docker compose exec -T postgres sh -c 'psql -U $POSTGRES_USER -d $POSTGRES_DB' 
    }
}

if ($Skip -notcontains "eval") {
    Invoke-Step "Avaliacao de nao regressao nexus-docs" "03-avaliacao-nexus-docs.log" {
        powershell -NoProfile -ExecutionPolicy Bypass -File scripts\eval.ps1 nexus-docs
    }
}

$lines = @(
    "# Pendencias da SPEC-018 - $stamp",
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

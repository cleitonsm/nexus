# Validacao da SPEC-020 no computador do autor: CT-200 (perfil qualidade) e a
# parte SonarQube do CT-165 (relatorio da release).
#
# Etapas:
#   1. sobe o SonarQube do perfil "qualidade" e espera ficar UP;
#   2. confere que a porta so escuta em 127.0.0.1;
#   3. roda scripts/metrics/sonar.sh e grava sonar.json (precisa de SONAR_TOKEN);
#   4. confere que nenhum arquivo versionado contem um token do SonarQube.
# Sem $env:SONAR_TOKEN, para depois da etapa 2 e explica como criar o token:
# o primeiro acesso (admin/admin) pede troca de senha, que e do autor.
# Grava um log por etapa e o resumo em docs/qa/relatorios/<data>-spec-020/ct200/.
#
# Uso (na raiz do repositorio, PowerShell):
#   $env:SONAR_TOKEN = "<token>"   # depois de cria-lo em http://127.0.0.1:9000
#   powershell -ExecutionPolicy Bypass -File scripts\validation\spec-020.ps1
param([string]$Tag = "")
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location (Join-Path $PSScriptRoot "..\..")
$root = (Get-Location).Path

$stamp = Get-Date -Format "yyyy-MM-dd"
$outRel = "docs/qa/relatorios/$stamp-spec-020$Tag/ct200"
$out = Join-Path $root $outRel
New-Item -ItemType Directory -Force -Path $out | Out-Null
Remove-Item -ErrorAction SilentlyContinue (Join-Path $out "FIM.txt")
$summary = New-Object System.Collections.Generic.List[string]
$failures = 0

function Invoke-Step([string]$name, [string]$log, [scriptblock]$command) {
    Write-Host "==> $name"
    "$name em andamento desde $(Get-Date -Format s)" | Out-File -Encoding utf8 (Join-Path $script:out "ETAPA.txt")
    $started = Get-Date
    $global:LASTEXITCODE = 0
    & $command *>&1 | ForEach-Object { "$_" } | Tee-Object -Variable captured | Out-Host
    $code = $LASTEXITCODE
    $captured | Out-File -Encoding utf8 (Join-Path $script:out $log)
    $minutes = [math]::Round(((Get-Date) - $started).TotalMinutes, 1)
    $mark = if ($code -eq 0) { "OK" } else { "FALHA ($code)" }
    if ($code -ne 0) { $script:failures++ }
    $script:summary.Add("| $name | $mark | $minutes min | $log |")
}

$port = if ($env:SONARQUBE_PORT) { $env:SONARQUBE_PORT } else { "9000" }
"commit: $(git rev-parse --short HEAD)`nbranch: $(git rev-parse --abbrev-ref HEAD)`ndata: $(Get-Date -Format s)" |
    Out-File -Encoding utf8 (Join-Path $out "00-ambiente.txt")

Invoke-Step "1. SonarQube no ar (perfil qualidade)" "01-servidor.log" {
    docker compose --profile qualidade up -d sonarqube
    $ok = $false
    for ($i = 0; $i -lt 60 -and -not $ok; $i++) {
        try { $s = Invoke-RestMethod -TimeoutSec 5 "http://127.0.0.1:$port/api/system/status"; $ok = ($s.status -eq "UP") } catch { }
        if (-not $ok) { Start-Sleep -Seconds 5 }
    }
    "status UP: $ok"
    if (-not $ok) { docker compose --profile qualidade logs --tail 80 sonarqube; $global:LASTEXITCODE = 1 }
}

Invoke-Step "2. Porta so em 127.0.0.1" "02-porta.log" {
    $bind = docker compose --profile qualidade port sonarqube 9000
    "bind: $bind"
    if ($bind -notmatch "^127\.0\.0\.1:") { $global:LASTEXITCODE = 1 }
}

if (-not $env:SONAR_TOKEN) {
    $msg = @(
        "SONAR_TOKEN nao definido: etapas 3 e 4 nao rodaram.",
        "1. Abra http://127.0.0.1:$port, entre com admin/admin e troque a senha.",
        "2. My Account > Security > Generate Tokens, tipo User Token (o de analise nao le a API de medidas).",
        "3. No PowerShell: `$env:SONAR_TOKEN = '<token>' e rode este script de novo."
    )
    $msg | Out-File -Encoding utf8 (Join-Path $out "03-token-pendente.txt")
    $msg | Out-Host
    $summary.Add("| 3. Analise | PENDENTE (sem SONAR_TOKEN) | - | 03-token-pendente.txt |")
} else {
    $bash = "C:\Program Files\Git\bin\bash.exe"
    if (-not (Test-Path $bash)) { $bash = "bash" }
    Invoke-Step "3. Analise de backend e frontend (sonar.sh)" "03-analise.log" {
        & $bash scripts/metrics/sonar.sh $outRel
    }
    Invoke-Step "4. Nenhum token versionado" "04-token-fora-do-git.log" {
        # Tokens do SonarQube comecam com squ_, sqa_ ou sqp_.
        $hits = git grep -n -I -E "sq[uap]_[0-9a-f]{20,}" -- . 2>$null
        # git grep sai com 1 quando nao acha nada: o resultado vem de $hits, nao do codigo de saida.
        if ($hits) { "token encontrado em arquivo versionado:"; $hits; $global:LASTEXITCODE = 1 } else { "nenhum token em arquivo versionado"; $global:LASTEXITCODE = 0 }
    }
}

$header = "# Validacao da SPEC-020 (CT-200) - $stamp`n`n| Etapa | Resultado | Tempo | Log |`n|---|---|---|---|"
(@($header) + $summary) -join "`n" | Out-File -Encoding utf8 (Join-Path $out "resumo.md")
"falhas: $failures" | Out-File -Encoding utf8 (Join-Path $out "FIM.txt")
Write-Host "Resumo em $outRel/resumo.md (falhas: $failures)"

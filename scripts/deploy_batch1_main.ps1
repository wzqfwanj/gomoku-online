param(
    [string]$Package = "",
    [string]$Remote = "dev",
    [string]$Base = "https://wkeeli.cn/gomoku",
    [switch]$CheckOnly,
    [switch]$SkipTests
)

# C Batch1 主站部署脚本（恢复公网后手动执行；不自动运行）。
# 前置：/opt/gomoku/backup-before-c-integration-20261218-082854.tar.gz 已在 dev（回滚用）。
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy_batch1_main.ps1 [-CheckOnly] [-SkipTests]
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
$deployDir = Join-Path (Split-Path $repo -Parent) "游戏平台-deploy"
if (-not $Package) {
    $cand = Get-ChildItem -Path $deployDir -Filter "gomoku-c-batch1-*.tar.gz" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    if ($cand) { $Package = $cand.FullName }
}
if (-not $Package -or -not (Test-Path -LiteralPath $Package)) { Write-Output "PACKAGE_NOT_FOUND: $Package"; exit 1 }
$pkgName = Split-Path -Leaf $Package
$hash = (Get-FileHash -LiteralPath $Package -Algorithm SHA256).Hash.ToLower()
Write-Output "package=$Package size=$((Get-Item -LiteralPath $Package).Length) sha256=$hash"
$probeUrl = "$Base/"
$code = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $probeUrl 2>$null)").Trim()
if ($code -ne "200") { Write-Output "NOT_READY http=$code"; exit 2 }
if ($CheckOnly) { Write-Output "READY (web + package ok; -CheckOnly no changes)"; exit 0 }
& ssh -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new $Remote "echo ssh-ok" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Output "SSH_NOT_READY"; exit 2 }
& scp -o BatchMode=yes $Package "${Remote}:/opt/gomoku/$pkgName"
if ($LASTEXITCODE -ne 0) { Write-Output "SCP_FAILED"; exit 3 }
$remoteCmd = @"
cd /opt/gomoku && tar xzf /opt/gomoku/$pkgName --no-same-owner && python3 -m py_compile server.py && systemctl restart gomoku && sleep 1.5 && systemctl is-active gomoku && curl -sS -m 5 http://127.0.0.1:8086/api/health && echo && curl -sS -m 8 -o /dev/null -w 'local-game=%{http_code}\n' http://127.0.0.1:8086/
"@
& ssh -o BatchMode=yes $Remote $remoteCmd
if ($LASTEXITCODE -ne 0) { Write-Output "REMOTE_DEPLOY_FAILED"; exit 4 }
$code = "000"
for ($i = 0; $i -lt 8; $i++) {
    $code = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $probeUrl 2>$null)").Trim()
    if ($code -eq "200") { break }
    Start-Sleep -Seconds 3
}
if ($code -ne "200") { Write-Output "PUBLIC_NOT_200 code=$code"; exit 5 }
Write-Output "DEPLOYED $Base/ (HTTP $code)"
if (-not $SkipTests) {
    Write-Output "== tests/test_forest_ui.py --base =="
    & python (Join-Path $repo "tests/test_forest_ui.py") --base "$Base/"
    if ($LASTEXITCODE -ne 0) { Write-Output "TEST_UI_FAILED"; exit 6 }
    Write-Output "== tests/test_e2e.py --base =="
    & python (Join-Path $repo "tests/test_e2e.py") --base "$Base/"
    if ($LASTEXITCODE -ne 0) { Write-Output "TEST_E2E_FAILED"; exit 7 }
}
Write-Output "DONE_BATCH1_MAIN_DEPLOYED"
exit 0

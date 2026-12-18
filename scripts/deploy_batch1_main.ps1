param(
    [string]$Package = "",
    [string]$Remote = "dev",
    [string]$Base = "https://wkeeli.cn/gomoku",
    [switch]$CheckOnly,
    [switch]$SkipTests
)

# C Batch1 主站部署脚本（手动执行；不自动运行）。
# 安全保护：校验本地 tar 结构（server.py + web/，不含 blender-preview）；远端备份 web/index.html 与
#           blender-preview/index.html；解压后校验 web/index.html 是「联机小游戏」再重启；不删除 preview 目录。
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

# tar 结构校验
$tarList = @(& tar -tzf $Package 2>$null)
if ($LASTEXITCODE -ne 0 -or $tarList.Count -lt 3) { Write-Output "TAR_LIST_FAILED"; exit 1 }
$hasServer = @($tarList | Where-Object { $_ -match '^server\.py$' }).Count -gt 0
$hasIndex = @($tarList | Where-Object { $_ -match '^web/index\.html$' }).Count -gt 0
$hasCss = @($tarList | Where-Object { $_ -match '^web/assets/blender/blender\.css$' }).Count -gt 0
$hasPreview = @($tarList | Where-Object { $_ -match 'blender-preview/' }).Count -gt 0
$badTop = @($tarList | Where-Object { $_ -and ($_ -notmatch '^(server\.py|web/)') }).Count
if (-not $hasServer -or -not $hasIndex -or -not $hasCss -or $hasPreview -or $badTop -gt 0) {
    Write-Output "BAD_MAIN_PACKAGE_STRUCTURE: server.py=$hasServer web/index.html=$hasIndex css=$hasCss preview=$hasPreview badTop=$badTop"
    exit 1
}
Write-Output "TAR_STRUCTURE_OK entries=$($tarList.Count)"

$probeUrl = "$Base/"
$code = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $probeUrl 2>$null)").Trim()
if ($code -ne "200") { Write-Output "NOT_READY http=$code"; exit 2 }
if ($CheckOnly) { Write-Output "READY (web + package structure ok; -CheckOnly no changes)"; exit 0 }

& ssh -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new $Remote "echo ssh-ok" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Output "SSH_NOT_READY"; exit 2 }
& scp -o BatchMode=yes $Package "${Remote}:/opt/gomoku/$pkgName"
if ($LASTEXITCODE -ne 0) { Write-Output "SCP_FAILED"; exit 3 }
$ts = Get-Date -Format "yyyyMMdd-HHmmss"
$remoteScript = @'
set -e
cd /opt/gomoku
cp -a web/index.html /opt/gomoku/index.html.bak-before-batch1-__TS__
cp -a web/blender-preview/index.html /opt/gomoku/blender-preview-index.html.bak-before-batch1-__TS__ 2>/dev/null || true
tar xzf /opt/gomoku/__PKG__ --no-same-owner
if ! grep -q '<title>联机小游戏' web/index.html; then
  echo 'GAME_INDEX_NOT_GAME_AFTER_EXTRACT -> restoring backup'
  cp -a /opt/gomoku/index.html.bak-before-batch1-__TS__ web/index.html
  exit 23
fi
python3 -m py_compile server.py
echo 'py ok'
systemctl restart gomoku
sleep 1.5
systemctl is-active gomoku
curl -sS -m 5 http://127.0.0.1:8086/api/health
echo
grep -o '<title>[^<]*' web/index.html | head -1
grep -c 'hero-home-day.webp' web/index.html
curl -sS -m 8 -o /dev/null -w 'local-game=%{http_code}\n' http://127.0.0.1:8086/
curl -sS -m 8 -o /dev/null -w 'local-gallery=%{http_code}\n' http://127.0.0.1:8086/blender-preview/
curl -sS -m 8 -o /dev/null -w 'local-g2=%{http_code}\n' http://127.0.0.1:8086/blender-preview/g2-batch1/
'@
$remoteScript = $remoteScript.Replace('__TS__', $ts).Replace('__PKG__', $pkgName) -replace "`r", ""
$remoteScript | ssh -o BatchMode=yes $Remote "bash -s"
if ($LASTEXITCODE -ne 0) { Write-Output "REMOTE_DEPLOY_FAILED"; exit 4 }
$code = "000"
for ($i = 0; $i -lt 8; $i++) {
    $code = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $probeUrl 2>$null)").Trim()
    if ($code -eq "200") { break }
    Start-Sleep -Seconds 3
}
if ($code -ne "200") { Write-Output "PUBLIC_NOT_200 code=$code"; exit 5 }
$gameHtml = "$(& curl.exe -sS -m 10 $probeUrl 2>$null)"
if ($gameHtml -notmatch '<title>联机小游戏') { Write-Output "PUBLIC_GAME_TITLE_NOT_GAME"; exit 5 }
Write-Output "DEPLOYED $Base/ (HTTP $code, title=联机小游戏)"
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

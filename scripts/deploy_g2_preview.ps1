param(
    [string]$Package = "",
    [string]$Remote = "dev",
    [string]$Base = "https://wkeeli.cn/gomoku",
    [switch]$CheckOnly,
    [switch]$SkipTests
)

# G2 Batch1 预览上线脚本（安全版：只动 web/blender-preview/，绝不触碰游戏 web/index.html）。
# 修复：包必须带 blender-preview/ 前缀；远端先解压到临时 stage，校验后再把 preview 子目录拷入
#       web/blender-preview/，并对比 web/index.html 前后 sha256 + 标题（联机小游戏）作为硬保护。
# 用法：
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy_g2_preview.ps1 -CheckOnly
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy_g2_preview.ps1
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
$deployDir = Join-Path (Split-Path $repo -Parent) "游戏平台-deploy"
if (-not $Package) {
    $cand = Get-ChildItem -Path $deployDir -Filter "g2-batch1-preview-*.tar.gz" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    if ($cand) { $Package = $cand.FullName }
}
if (-not $Package -or -not (Test-Path -LiteralPath $Package)) { Write-Output "PACKAGE_NOT_FOUND: $Package"; exit 1 }
$pkgName = Split-Path -Leaf $Package
$hash = (Get-FileHash -LiteralPath $Package -Algorithm SHA256).Hash.ToLower()
Write-Output "package=$Package size=$((Get-Item -LiteralPath $Package).Length) sha256=$hash"

# 0) 本地 tar 结构校验：必须全部在 blender-preview/ 下，且含 gallery index 与 g2-batch1/index.html
$tarList = @(& tar -tzf $Package 2>$null)
if ($LASTEXITCODE -ne 0 -or $tarList.Count -lt 3) { Write-Output "TAR_LIST_FAILED"; exit 1 }
$bad = @($tarList | Where-Object { $_ -and ($_ -notmatch '^blender-preview/') })
$hasIndex = @($tarList | Where-Object { $_ -match '^blender-preview/index\.html$' }).Count -gt 0
$hasG2 = @($tarList | Where-Object { $_ -match '^blender-preview/g2-batch1/index\.html$' }).Count -gt 0
if ($bad.Count -gt 0 -or -not $hasIndex -or -not $hasG2) {
    Write-Output "BAD_PACKAGE_STRUCTURE: 包内必须全部以 blender-preview/ 为前缀且含 blender-preview/index.html 与 blender-preview/g2-batch1/index.html；拒绝解压（避免覆盖游戏首页）。bad=$($bad.Count) hasIndex=$hasIndex hasG2=$hasG2"
    exit 1
}
Write-Output "TAR_STRUCTURE_OK entries=$($tarList.Count)"

# 1) 公网恢复探测：/gomoku/ 200 才继续
$probeUrl = "$Base/"
$code = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $probeUrl 2>$null)").Trim()
if ($code -ne "200") { Write-Output "NOT_READY http=$code"; exit 2 }
if ($CheckOnly) { Write-Output "READY (web + package structure ok; -CheckOnly no changes made)"; exit 0 }

# 2) SSH 探测
& ssh -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new $Remote "echo ssh-ok" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Output "SSH_NOT_READY"; exit 2 }

# 3) 上传 + 安全 stage 解压 + 只拷贝 preview 子目录 + 游戏首页硬校验
& scp -o BatchMode=yes $Package "${Remote}:/opt/gomoku/$pkgName"
if ($LASTEXITCODE -ne 0) { Write-Output "SCP_FAILED"; exit 3 }
$ts = Get-Date -Format "yyyyMMdd-HHmmss"
$remoteScript = @'
set -e
cd /opt/gomoku
BEFORE=$(sha256sum web/index.html | cut -d' ' -f1)
if ! grep -q '<title>联机小游戏' web/index.html; then echo 'GAME_INDEX_NOT_GAME_BEFORE'; exit 20; fi
STAGE=web/.preview-stage-__TS__
rm -rf "$STAGE"
mkdir -p "$STAGE"
tar xzf /opt/gomoku/__PKG__ -C "$STAGE" --no-same-owner
test -f "$STAGE/blender-preview/index.html"
test -f "$STAGE/blender-preview/g2-batch1/index.html"
cp -a "$STAGE/blender-preview/index.html" web/blender-preview/index.html
rm -rf web/blender-preview/g2-batch1
cp -a "$STAGE/blender-preview/g2-batch1" web/blender-preview/g2-batch1
AFTER=$(sha256sum web/index.html | cut -d' ' -f1)
if [ "$BEFORE" != "$AFTER" ]; then echo "GAME_INDEX_CHANGED_ABORT before=$BEFORE after=$AFTER"; exit 21; fi
rm -rf "$STAGE"
if ! grep -q '<title>联机小游戏' web/index.html; then echo 'GAME_INDEX_NOT_GAME_AFTER'; exit 22; fi
echo EXTRACT_OK
echo "index_sha=$AFTER (unchanged)"
curl -sS -m 8 -o /dev/null -w 'local-game=%{http_code}\n' http://127.0.0.1:8086/
curl -sS -m 8 -o /dev/null -w 'local-gallery=%{http_code}\n' http://127.0.0.1:8086/blender-preview/
curl -sS -m 8 -o /dev/null -w 'local-g2=%{http_code}\n' http://127.0.0.1:8086/blender-preview/g2-batch1/
'@
$remoteScript = $remoteScript.Replace('__TS__', $ts).Replace('__PKG__', $pkgName) -replace "`r", ""
$remoteScript | ssh -o BatchMode=yes $Remote "bash -s"
if ($LASTEXITCODE -ne 0) { Write-Output "REMOTE_EXTRACT_FAILED"; exit 4 }

# 4) 公网验证（最多等 8×3s）
$code = "000"
$g2Url = "$Base/blender-preview/g2-batch1/"
$gameUrl = "$Base/"
for ($i = 0; $i -lt 8; $i++) {
    $code = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $g2Url 2>$null)").Trim()
    if ($code -eq "200") { break }
    Start-Sleep -Seconds 3
}
if ($code -ne "200") { Write-Output "PUBLIC_G2_NOT_200 code=$code"; exit 5 }
$gcode = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $gameUrl 2>$null)").Trim()
if ($gcode -ne "200") { Write-Output "PUBLIC_GAME_NOT_200 code=$gcode"; exit 5 }
$gameHtml = "$(& curl.exe -sS -m 10 $gameUrl 2>$null)"
if ($gameHtml -notmatch '<title>联机小游戏') { Write-Output "PUBLIC_GAME_TITLE_NOT_GAME"; exit 5 }
Write-Output "PUBLISHED $g2Url (HTTP $code); game=$gcode title=联机小游戏"

# 5) 线上自测
if (-not $SkipTests) {
    Write-Output "== tests/test_g2_preview.py =="
    & python (Join-Path $repo "tests/test_g2_preview.py")
    if ($LASTEXITCODE -ne 0) { Write-Output "TEST_G2_FAILED"; exit 6 }
    Write-Output "== tests/test_blender_preview.py =="
    & python (Join-Path $repo "tests/test_blender_preview.py")
    if ($LASTEXITCODE -ne 0) { Write-Output "TEST_GALLERY_FAILED"; exit 7 }
}
Write-Output "DONE_G2_PREVIEW_PUBLISHED"
exit 0

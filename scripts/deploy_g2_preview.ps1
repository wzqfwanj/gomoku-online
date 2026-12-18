param(
    [string]$Package = "",
    [string]$Remote = "dev",
    [string]$Base = "https://wkeeli.cn/gomoku",
    [switch]$CheckOnly,
    [switch]$SkipTests
)

# G2 Batch1 预览上线脚本（只动 web/blender-preview/，不碰游戏主文件）。
# 用法示例：
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy_g2_preview.ps1 -CheckOnly   # 仅检查是否恢复/包是否存在
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy_g2_preview.ps1              # 恢复后执行：上传→解压→验证→线上自测
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy_g2_preview.ps1 -Package C:\path\g2-batch1-preview-xxx.tar.gz -SkipTests
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
$deployDir = Join-Path (Split-Path $repo -Parent) "游戏平台-deploy"
if (-not $Package) {
    $cand = Get-ChildItem -Path $deployDir -Filter "g2-batch1-preview-*.tar.gz" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    if ($cand) { $Package = $cand.FullName }
}
if (-not $Package -or -not (Test-Path -LiteralPath $Package)) {
    Write-Output "PACKAGE_NOT_FOUND: $Package"
    exit 1
}
$pkgName = Split-Path -Leaf $Package
$hash = (Get-FileHash -LiteralPath $Package -Algorithm SHA256).Hash.ToLower()
Write-Output "package=$Package size=$((Get-Item -LiteralPath $Package).Length) sha256=$hash"

# 1) 公网恢复探测：/gomoku/ 200 才继续
$probeUrl = "$Base/"
$code = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $probeUrl 2>$null)").Trim()
if ($code -ne "200") {
    Write-Output "NOT_READY http=$code (wait for Aliyun public network recovery / top-up)"
    exit 2
}
if ($CheckOnly) {
    Write-Output "READY (web + package ok; no changes made because -CheckOnly)"
    exit 0
}

# 2) SSH 探测
& ssh -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new $Remote "echo ssh-ok" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Output "SSH_NOT_READY (curl=200 but ssh failed; retry later)"
    exit 2
}

# 3) 上传并解压到 /opt/gomoku/web（包内路径为 blender-preview/...，不要 strip-components）
& scp -o BatchMode=yes $Package "${Remote}:/opt/gomoku/$pkgName"
if ($LASTEXITCODE -ne 0) { Write-Output "SCP_FAILED"; exit 3 }
$ts = Get-Date -Format "yyyyMMdd-HHmmss"
$remoteCmd = @"
cd /opt/gomoku && cp -a web/blender-preview/index.html web/blender-preview/index.html.bak-before-g2-$ts && cd web && tar xzf /opt/gomoku/$pkgName --no-same-owner && echo EXTRACT_OK && curl -sS -m 8 -o /dev/null -w 'local-g2=%{http_code}\n' http://127.0.0.1:8086/blender-preview/g2-batch1/ && curl -sS -m 8 -o /dev/null -w 'local-gallery=%{http_code}\n' http://127.0.0.1:8086/blender-preview/ && curl -sS -m 8 -o /dev/null -w 'local-game=%{http_code}\n' http://127.0.0.1:8086/
"@
& ssh -o BatchMode=yes $Remote $remoteCmd
if ($LASTEXITCODE -ne 0) { Write-Output "REMOTE_EXTRACT_FAILED"; exit 4 }

# 4) 公网验证（最多等 8×3s）
$code = "000"
$g2Url = "$Base/blender-preview/g2-batch1/"
for ($i = 0; $i -lt 8; $i++) {
    $code = ("$(& curl.exe -sS -m 10 -o NUL -w '%{http_code}' $g2Url 2>$null)").Trim()
    if ($code -eq "200") { break }
    Start-Sleep -Seconds 3
}
if ($code -ne "200") { Write-Output "PUBLIC_NOT_200 code=$code"; exit 5 }
Write-Output "PUBLISHED $Base/blender-preview/g2-batch1/ (HTTP $code)"

# 5) 线上自测（如需跳过加 -SkipTests）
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

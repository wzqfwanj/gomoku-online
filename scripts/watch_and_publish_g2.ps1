param(
    [int]$IntervalSec = 30,
    [int]$MaxMinutes = 180,
    [string]$LogFile = "",
    [string]$Remote = "dev",
    [string]$Base = "https://wkeeli.cn/gomoku"
)

# 低频率守候 wkeeli 恢复：一旦 /gomoku/ 返回 200（阿里云欠费缴清、公网恢复），
# 立刻调用 deploy_g2_preview.ps1 发布 G2 Batch1 预览并跑线上自测。
# 只发布预览（不改游戏主文件/不重启服务）；Batch1 主站部署另用 scripts/deploy_batch1_main.ps1。
$repo = Split-Path -Parent $PSScriptRoot
$deployDir = Join-Path (Split-Path $repo -Parent) "游戏平台-deploy"
if (-not $LogFile) { $LogFile = Join-Path $deployDir "auto-publish-g2.log" }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $LogFile) | Out-Null

function Log([string]$msg) {
    $line = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $msg"
    Add-Content -LiteralPath $LogFile -Value $line -Encoding UTF8
    Write-Output $line
}

$deadline = (Get-Date).AddMinutes($MaxMinutes)
Log "watcher start interval=${IntervalSec}s max=${MaxMinutes}min deploy=$deployDir"
$failCount = 0
while ((Get-Date) -lt $deadline) {
    $probeUrl = "$Base/"
    $code = ("$(& curl.exe -sS -m 8 -o NUL -w '%{http_code}' $probeUrl 2>$null)").Trim()
    if ($code -eq "200") {
        $g2Probe = "$Base/blender-preview/g2-batch1/"
        $g2code = ("$(& curl.exe -sS -m 8 -o NUL -w '%{http_code}' $g2Probe 2>$null)").Trim()
        if ($g2code -eq "200") {
            Log "ALREADY_PUBLISHED G2 preview already 200: $g2Probe"
            exit 0
        }
        Log "RECOVERED /gomoku/ HTTP 200 -> deploying G2 preview"
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "deploy_g2_preview.ps1") -Remote $Remote -Base $Base *>> $LogFile
        $rc = $LASTEXITCODE
        Log "deploy_g2_preview exit=$rc"
        if ($rc -eq 0) {
            Log "SUCCESS G2 Batch1 preview live: $Base/blender-preview/g2-batch1/"
            exit 0
        }
        $failCount++
        if ($failCount -ge 3) {
            Log "deploy failed $failCount times; STOP (no further retries; inspect log and deploy_g2_preview.ps1)"
            exit 1
        }
        Log "deploy attempt failed (#$failCount); retry in 90s"
        Start-Sleep -Seconds 90
    } else {
        Start-Sleep -Seconds $IntervalSec
    }
}
Log "watcher timeout after ${MaxMinutes}min (last http=$code); no publish"
exit 2

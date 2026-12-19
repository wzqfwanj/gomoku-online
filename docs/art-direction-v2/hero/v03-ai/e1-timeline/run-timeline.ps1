# E1 timeline generation runner (resume after Bailian top-up; stops on first error; no auto-retry)
# Usage: pwsh -File docs/art-direction-v2/hero/v03-ai/e1-timeline/run-timeline.ps1
# Requires: bl CLI 2.24.0 + Bailian account in good standing (Arrearage blocks all calls).
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)))
$b = Join-Path $root 'docs/art-direction-v2/hero/v03-ai'
$env:BAILIAN_CALLER_TYPE='agent'; $env:BAILIAN_CALLER_NAME='deepseek-harness'; $env:BAILIAN_SKILL_NAME='bailian-gen'; $env:BAILIAN_SKILL_VERSION='2.24.0'
$neg='文字,字母,数字,水印,签名,logo,UI,按钮,边框,分格,3D,塑料,扁平矢量,照片,动漫,大白眼,多手指,畸形手,多耳,多尾,恐怖,阴森,过暗,纯黑,杂乱,新人物,换场景,换角色'
$day = Join-Path $b 'gen-e1pol-r1/e1pol1_004.png'
$night = Join-Path $b 'gen-e1pol-night/e1night_003.png'
$mobDay = Join-Path $b 'gen-e1pol-mobile/e1mob_003.png'
$mobNight = Join-Path $b 'gen-e1pol-mobile-night/e1mobnight_001.png'
# Desktop 6 segments (n=2 each = 12 images)
$jobs = @(
  @('TL-1-dawn.txt', $day, 'gen-tl-dawn', 'tldawn'),
  @('TL-2-morning.txt', $day, 'gen-tl-morning', 'tlmorning'),
  @('TL-3-noon.txt', $day, 'gen-tl-noon', 'tlnoon'),
  @('TL-4-dusk.txt', $day, 'gen-tl-dusk', 'tldusk'),
  @('TL-5-night.txt', $night, 'gen-tl-night', 'tlnight'),
  @('TL-6-late.txt', $night, 'gen-tl-late', 'tllate'),
  # Mobile 2 key states (n=2 each = 4 images) — optional; remove if not wanted
  @('TL-M1-dawn.txt', $mobDay, 'gen-tl-mobile-dawn', 'tlmobdawn'),
  @('TL-M2-late.txt', $mobNight, 'gen-tl-mobile-late', 'tlmoblate')
)
foreach ($j in $jobs) {
  $pf = Join-Path $b ('prompts/' + $j[0]); $prompt = Get-Content $pf -Raw -Encoding UTF8
  $outDir = Join-Path $b $j[2]
  $size = if ($j[0] -like 'TL-M*') { '1536*1920' } else { '16:9' }
  Write-Host "== $($j[0]) -> $($j[2]) ($size, n=2)"
  & bl image edit --image $j[1] --prompt $prompt --negative-prompt $neg --size $size --n 2 --watermark false --prompt-extend false --out-dir $outDir --out-prefix $j[3] --output json 2>&1 | Tee-Object -FilePath (Join-Path $b ($j[2] + '-log.json')) | Select-Object -Last 6
  if ($LASTEXITCODE -ne 0) { Write-Host "STOP: $($j[0]) failed (exit $LASTEXITCODE) — likely Arrearage; do not retry; report to lead."; break }
}
$env:BAILIAN_CALLER_TYPE=$null; $env:BAILIAN_CALLER_NAME=$null; $env:BAILIAN_SKILL_NAME=$null; $env:BAILIAN_SKILL_VERSION=$null

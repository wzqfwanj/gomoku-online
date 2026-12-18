#!/usr/bin/env python3
"""把 dev2 的 C 水彩手绘 3D 原始 PNG 压缩成运行时 WebP（Batch 1 / P0）。

用法：
  python tests/build_blender_assets.py \
      --src assets-src/blender/out/final/c_watercolor \
      --out web/assets/blender --allow-missing

规则（与 docs/BLENDER-ASSET-SPEC.md / docs/BLENDER-INTEGRATION-MAP.md 一致）：
  hero_home_day/night.png 1040×1200 RGBA（实际 alpha 全 255 → RGB WebP）→ hero-home-{day,night}.webp ≤220KB
  char_owl/bunny/raccoon_day/night.png 1024×896 → 384×336 RGBA WebP ≤55KB
  icon_gomoku/llk/monopoly_day/night.png 1024×1024 → 192×192 RGBA WebP ≤22KB
  avatar_owl/bunny.png → 192×192 avatars/*.webp ≤20KB（如存在）
自动在质量 88→72 间选择第一个 ≤ 上限的值；仍超限则报错。不会修改原始 PNG。
"""
import argparse
import sys
from pathlib import Path

from PIL import Image

# (src template, out template, web size, alpha?, limit bytes, pre-resize?)
ITEMS = [
    ("hero/hero_home_{t}.png", "hero-home-{t}.webp", (1040, 1200), False, 220 * 1024, False),
    ("characters/char_owl_{t}.png", "characters/owl-{t}.webp", (384, 336), True, 55 * 1024, True),
    ("characters/char_bunny_{t}.png", "characters/bunny-{t}.webp", (384, 336), True, 55 * 1024, True),
    ("characters/char_raccoon_{t}.png", "characters/raccoon-{t}.webp", (384, 336), True, 60 * 1024, True),
    ("icons/icon_gomoku_{t}.png", "icons/gomoku-{t}.webp", (192, 192), True, 22 * 1024, True),
    ("icons/icon_llk_{t}.png", "icons/llk-{t}.webp", (192, 192), True, 22 * 1024, True),
    ("icons/icon_monopoly_{t}.png", "icons/monopoly-{t}.webp", (192, 192), True, 22 * 1024, True),
]
# --- G2 Batch 2（A 浣熊已在上面 characters 里；下面是 LLK / 五子棋 / 大富翁）---
for _n in range(1, 17):
    ITEMS.append(("llk/llk_tile_%02d.png" % _n, "llk/tile-%02d.webp" % _n, (160, 160), True, 14 * 1024, True))
ITEMS += [
    # 五子棋棋盘：优先完整 15×15 网格版；另有 blank 备选放 optional
    ("gomoku/gomoku_board_{t}.png", "gomoku/board-{t}.webp", (1024, 1024), False, 140 * 1024, False),
    ("gomoku/gomoku_stone_black_{t}.png", "gomoku/stone-black-{t}.webp", (128, 128), True, 12 * 1024, True),
    ("gomoku/gomoku_stone_white_{t}.png", "gomoku/stone-white-{t}.webp", (128, 128), True, 12 * 1024, True),
    # 大富翁 P0
    ("monopoly/mono_icon_go.png", "monopoly/icon-go.webp", (160, 160), True, 14 * 1024, True),
    ("monopoly/mono_icon_jail.png", "monopoly/icon-jail.webp", (160, 160), True, 14 * 1024, True),
    ("monopoly/mono_icon_free.png", "monopoly/icon-free.webp", (160, 160), True, 14 * 1024, True),
    ("monopoly/mono_icon_gotojail.png", "monopoly/icon-gotojail.webp", (160, 160), True, 14 * 1024, True),
    ("monopoly/mono_icon_chance.png", "monopoly/icon-chance.webp", (160, 160), True, 14 * 1024, True),
    ("monopoly/mono_icon_tax.png", "monopoly/icon-tax.webp", (160, 160), True, 14 * 1024, True),
    ("monopoly/mono_dice_{t}.png", "monopoly/dice-{t}.webp", (384, 256), True, 35 * 1024, True),
    ("monopoly/mono_token_black.png", "monopoly/token-black.webp", (160, 160), True, 14 * 1024, True),
    ("monopoly/mono_token_white.png", "monopoly/token-white.webp", (160, 160), True, 14 * 1024, True),
    ("monopoly/mono_house.png", "monopoly/house.webp", (64, 64), True, 6 * 1024, True),
    ("monopoly/mono_hotel.png", "monopoly/hotel.webp", (64, 64), True, 6 * 1024, True),
]
OPTIONAL_ITEMS = [
    ("characters/avatar_owl.png", "avatars/owl.webp", (192, 192), True, 20 * 1024, True),
    ("characters/avatar_bunny.png", "avatars/bunny.webp", (192, 192), True, 20 * 1024, True),
    ("characters/avatar_raccoon.png", "avatars/raccoon.webp", (192, 192), True, 20 * 1024, True),
    # 五子棋备选盘（Canvas 画网格方案）与大富翁 P1
    ("gomoku/gomoku_board_blank_{t}.png", "gomoku/board-blank-{t}.webp", (1024, 1024), False, 140 * 1024, False),
    ("monopoly/mono_board_bg_{t}.png", "monopoly/board-bg-{t}.webp", (1024, 1024), False, 100 * 1024, False),
    ("monopoly/mono_property_card_{t}.png", "monopoly/property-card-{t}.webp", (512, 512), True, 40 * 1024, True),
    # --- G2 Batch3（E）：背景 / char_fox / 5 头像 / UI 装饰 ---
    ("characters/avatar_deer.png", "avatars/deer.webp", (192, 192), True, 20 * 1024, True),
    ("characters/avatar_squirrel.png", "avatars/squirrel.webp", (192, 192), True, 20 * 1024, True),
    ("characters/avatar_bird.png", "avatars/bird.webp", (192, 192), True, 20 * 1024, True),
    ("characters/avatar_fox.png", "avatars/fox.webp", (192, 192), True, 20 * 1024, True),
    ("characters/avatar_bear.png", "avatars/bear.webp", (192, 192), True, 20 * 1024, True),
    ("ui/ui_deco_title.png", "ui/deco-title.webp", (256, 256), True, 24 * 1024, True),
    ("ui/ui_loading_mushroom.png", "ui/loading-mushroom.webp", (192, 192), True, 16 * 1024, True),
    ("ui/ui_music_note.png", "ui/music-note.webp", (128, 128), True, 12 * 1024, True),
    ("ui/ui_panel_paper.png", "ui/panel-paper.webp", (512, 384), True, 40 * 1024, True),
    ("ui/ui_voice_mic.png", "ui/voice-mic.webp", (160, 160), True, 14 * 1024, True),
]
# Batch3 背景（1600×1000 ≤150KB）可能需要更低质量；按序尝试。
ITEMS += [
    ("backgrounds/bg_home_{t}.png", "backgrounds/home-{t}.webp", (1600, 1000), False, 150 * 1024, False),
    ("backgrounds/bg_gomoku_{t}.png", "backgrounds/gomoku-{t}.webp", (1600, 1000), False, 150 * 1024, False),
    ("backgrounds/bg_llk_{t}.png", "backgrounds/llk-{t}.webp", (1600, 1000), False, 150 * 1024, False),
    ("backgrounds/bg_monopoly_{t}.png", "backgrounds/monopoly-{t}.webp", (1600, 1000), False, 150 * 1024, False),
    ("characters/char_fox_{t}.png", "characters/fox-{t}.webp", (384, 336), True, 55 * 1024, True),
]
QUALITIES = [88, 86, 84, 82, 80, 78, 76, 74, 72, 70, 68, 66, 64]


def encode(src, dst, size, want_alpha, limit, resize):
    im = Image.open(src).convert("RGBA")
    if resize and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    # 全不透明的大图（hero）转 RGB 减小体积；其余保留 RGBA（透明底/抗锯齿）。
    use_rgb = (not want_alpha) or (im.getchannel("A").getextrema() == (255, 255))
    if use_rgb:
        im = im.convert("RGB")
    dst.parent.mkdir(parents=True, exist_ok=True)
    for q in QUALITIES:
        kwargs = dict(quality=q, method=6)
        if not use_rgb:
            kwargs["alpha_quality"] = 90
        im.save(dst, "WEBP", **kwargs)
        n = dst.stat().st_size
        if n <= limit:
            return q, n, ("RGB" if use_rgb else "RGBA")
    raise RuntimeError("%s: 即使 q=%d 仍 %.1fKB > 上限 %.1fKB" % (dst, QUALITIES[-1], n / 1024.0, limit / 1024.0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="assets-src/blender/out/final/c_watercolor")
    ap.add_argument("--out", default="web/assets/blender")
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--only", default="", help="仅处理输出文件名包含该子串的项（调试用）")
    args = ap.parse_args()
    src, out = Path(args.src), Path(args.out)
    rows, missing, failed = [], [], []
    todo = []
    for tmpl, otmpl, size, alpha, limit, resize in ITEMS:
        if "{t}" in tmpl:
            for t in ("day", "night"):
                todo.append((tmpl.format(t=t), otmpl.format(t=t), size, alpha, limit, resize, True))
        else:
            todo.append((tmpl, otmpl, size, alpha, limit, resize, True))
    for tmpl, otmpl, size, alpha, limit, resize in OPTIONAL_ITEMS:
        if "{t}" in tmpl:
            for t in ("day", "night"):
                todo.append((tmpl.format(t=t), otmpl.format(t=t), size, alpha, limit, resize, False))
        else:
            todo.append((tmpl, otmpl, size, alpha, limit, resize, False))
    for rel, orel, size, alpha, limit, resize, required in todo:
        if args.only and args.only not in orel:
            continue
        s, d = src / rel, out / orel
        if not s.exists():
            if required:
                missing.append(rel)
                print("  MISSING  %-40s -> %s" % (rel, orel))
            continue
        try:
            q, n, mode = encode(s, d, size, alpha, limit, resize)
            rows.append((orel, "%dx%d %s q%d" % (size[0], size[1], mode, q), "%.1fKB" % (n / 1024.0), "%.0fKB" % (limit / 1024.0)))
            print("  OK  %-34s %-24s %7.1fKB  (limit %.0fKB)" % (orel, "%dx%d %s q%d" % (size[0], size[1], mode, q), n / 1024.0, limit / 1024.0))
        except Exception as e:
            failed.append(str(e))
            print("  FAIL  %s: %s" % (rel, e))
    print("\nbuilt %d files; missing %d; failed %d" % (len(rows), len(missing), len(failed)))
    if failed or (missing and not args.allow_missing):
        if missing:
            print("missing required:", ", ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

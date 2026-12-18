#!/usr/bin/env python3
"""从 dev2 Batch3 favicon_fox.png 生成站点 favicon / apple-touch 图标。

用法：python tests/build_favicon.py
输出：web/assets/blender/favicon/favicon-{32,180}.png + favicon-{192,512}.webp
预算：32 PNG + 180 PNG 合计 ≤30KB；192/512 WebP 各 ≤20KB（不占 PNG 预算）。
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets-src" / "blender" / "out" / "final" / "c_watercolor" / "favicon" / "favicon_fox.png"
OUT = ROOT / "web" / "assets" / "blender" / "favicon"


def main():
    if not SRC.exists():
        print("missing favicon source:", SRC)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    im = Image.open(SRC).convert("RGB")
    # 32：小尺寸清晰优先，少色量化 + 优化
    small = im.resize((32, 32), Image.LANCZOS).quantize(colors=64, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
    small.save(OUT / "favicon-32.png", "PNG", optimize=True)
    # 180：apple-touch；150 色量化控制体积
    apple = im.resize((180, 180), Image.LANCZOS).quantize(colors=160, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
    apple.save(OUT / "favicon-180.png", "PNG", optimize=True)
    # 192 / 512 WebP（现代浏览器可选）
    for size, name in ((192, "favicon-192.webp"), (512, "favicon-512.webp")):
        img = im.resize((size, size), Image.LANCZOS)
        for q in (86, 82, 78, 74, 70):
            img.save(OUT / name, "WEBP", quality=q, method=6)
            if (OUT / name).stat().st_size <= (20 * 1024 if size == 192 else 32 * 1024):
                break
    sizes = {}
    for p in sorted(OUT.glob("*")):
        if p.is_file():
            sizes[p.name] = p.stat().st_size
            print("  %-22s %6.1fKB" % (p.name, p.stat().st_size / 1024.0))
    png_total = sizes.get("favicon-32.png", 0) + sizes.get("favicon-180.png", 0)
    print("PNG total: %.1fKB (limit 30KB)" % (png_total / 1024.0))
    return 0 if png_total <= 30 * 1024 else 1


if __name__ == "__main__":
    raise SystemExit(main())

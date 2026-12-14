#!/usr/bin/env python3
"""スプライト・アートのビルドツール。

art/<id>.json （palette + 32×32 の文字グリッド）を読み、
128×128 の PNG（nearest 拡大）を assets/sprites/... へ書き出す。
manifest.json の size も更新する。

使い方:
  python3 tools/pixel-editor/build_sprites.py --check     # 検証のみ
  python3 tools/pixel-editor/build_sprites.py --preview art/x.json  # プレビューPNG
  python3 tools/pixel-editor/build_sprites.py             # 全件ビルド＋書き込み
"""
from __future__ import annotations

import argparse
import json
import pathlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]  # rpg-task/
ART = pathlib.Path(__file__).resolve().parent / "art"
MANIFEST = ROOT / "assets" / "sprites" / "manifest.json"

OUT_SIZE = 128


def load_art(path: pathlib.Path) -> Image.Image:
    data = json.loads(path.read_text(encoding="utf-8"))
    pal = {k: v for k, v in data["palette"].items() if k != "."}
    rows = data["rows"]
    n = len(rows)
    if n != data.get("size", 32):
        raise ValueError(f"{path.name}: rows={n} but size={data.get('size')}")
    for i, r in enumerate(rows):
        if len(r) != n:
            raise ValueError(f"{path.name}: row {i} len={len(r)} != {n}")
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch not in pal:
                raise ValueError(f"{path.name}: unknown palette char {ch!r} at ({x},{y})")
            h = pal[ch].lstrip("#")
            img.putpixel((x, y), (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255))
    return img


def upscale(img: Image.Image, size: int) -> Image.Image:
    resample = getattr(Image, "Resampling", Image).NEAREST
    return img.resize((size, size), resample)


def manifest_path_for(sprite_id: str) -> str | None:
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for e in man:
        if e.get("id") == sprite_id:
            return f"assets/sprites/{e['category']}/{e['subcategory']}/{e['filename']}"
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--preview", default=None, help="art file to preview into scratch")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()

    files = sorted(ART.glob("*.json"))
    print(f"art files: {len(files)}")
    if args.preview:
        p = pathlib.Path(args.preview)
        img = load_art(p)
        out = pathlib.Path.home() / ".hermes/cache/scratch" / (p.stem + "_preview.png")
        upscale(img, 512).save(out)
        print("preview:", out)
        return

    if args.check:
        for f in files:
            load_art(f)
        print("all art files valid")
        return

    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    written = 0
    for f in files:
        sid = f.stem
        rel = manifest_path_for(sid)
        if not rel:
            print(f"  ! {sid}: manifest に無い（skip）")
            continue
        img = upscale(load_art(f), OUT_SIZE)
        dst = ROOT / rel
        if not args.no_write:
            img.save(dst, optimize=True)
            # 共有パッケージ側にも同じPNGがある（同一内容）。両方更新する。
            mirror = ROOT.parents[1] / "packages" / "takamagahara_ui" / rel
            if mirror.exists():
                img.save(mirror, optimize=True)
            written += 1
        for e in man:
            if e.get("id") == sid:
                e["size"] = f"{OUT_SIZE}x{OUT_SIZE}"
                break
        print(f"  ✓ {sid} -> {rel} ({draw_size(img)})")
    if not args.no_write:
        MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {written} sprites + manifest")


def draw_size(img: Image.Image) -> str:
    bbox = img.getbbox()
    if not bbox:
        return "empty"
    return f"bbox {bbox[2]-bbox[0]}x{bbox[3]-bbox[1]}"


if __name__ == "__main__":
    main()

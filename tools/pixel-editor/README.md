# 八百万ドット絵エディター

rpg-task のスプライト（キャラクター・武器）を **ドット絵（ピクセルアート）として作る・直す** ための道具。

## 開く

```
http://100.111.121.101:8390/tools/pixel-editor/    ← 同じ Tailscale 内の端末から開ける
```

`pixel-editor.service`（systemd --user）が常駐。落ちたら
`systemctl --user restart pixel-editor.service`。

## 機能

- 盤面 16/24/32/48/64（既定 32×32）、拡大率可変、グリッド表示
- 道具: 鉛筆 / 消しゴム / 塗りつぶし / 直線 / スポイト（キー 1〜5）
- 左右対称、undo / redo（Ctrl+Z / Ctrl+Shift+Z、最大80手）
- パレット（和風32色・カスタム追加・localStorage保存）
- **下絵（参照）**: 右の一覧から既存スプライトを選ぶと、その画像が薄く下に表示され、上から描き起こせる（濃さスライダー）
- **保存**: 選んだスプライトのファイルへそのまま PNG を書き戻す（128px へ最近傍拡大）
- プレビュー: 実寸 128 / 小 48 の2種
- PNGダウンロード

## 保存の仕組み

- `POST /api/save {path, png(dataURL), size}` → `assets/sprites/...` に書き込み、`manifest.json` の `size` を更新
- `path` は `assets/sprites/` 配下の `.png` のみ（`..` は拒否）
- 注意: エディターからの保存は **rpg-task 側の assets のみ**を書く。
  `packages/takamagahara_ui/assets/sprites/` の複製は `build_sprites.py` が両方へ書く。

## アートの正本（`art/*.json`）

```
{"size": 32, "palette": {"K": "#101018", ...}, "rows": ["...32文字 x 32行..."]}
```
- `'.'` は透明。palette のキーは1文字。1色 = #rrggbb。
- 32×32 で描き、128×128 へ最近傍拡大して書き出す（整数倍なのでドットが整う）。

## ビルド

```bash
cd ~/Takamagahara/utsushiyo/rpg-task/tools/pixel-editor
python3 build_sprites.py --check                    # 全artの書式検証のみ
python3 build_sprites.py --preview art/<id>.json    # 512pxプレビューを ~/.hermes/cache/scratch へ
python3 build_sprites.py                            # 全artを 128px PNG にして assets へ書き込み（+ manifest 更新）
python3 build_sprites.py --no-write                 # 書き込まず確認だけ
```

## なぜ 115px → 128px にしたか

旧スプライトは 115×115 で、しかも 3000 色超の**AI生成ラスタを縮小しただけのもの**
（ドットが滲み、アウトラインも無い）。アプリ側に 115 を前提にしたコードは無いので、
32×32 を整数4倍できる **128×128** に揃えて、真のドット絵にした。

## ファイル

| ファイル | 役割 |
|---|---|
| `index.html` | エディター本体（単一ファイル・依存なし） |
| `server.py` | 静的配信＋`/api/save`（stdlib のみ） |
| `build_sprites.py` | art/*.json → PNG ビルド＋manifest 更新 |
| `art/*.json` | スプライトの正本（32×32 文字グリッド＋パレット） |

## スタイル規約（art を足すとき）

- 2〜2.5頭身のちびキャラ、正面立ち絵、背景は透過
- シルエット外周に1pxの濃色アウトライン（`K` = `#101018`）を必ず回す
- 左上光源。ハイライトは左上、影は右下
- 使う色は16色以内。ディザリングは使わない
- 武器は手に持たせる（浮かせない）。刃先は尖らせる
- キャンバス端1pxは透明の余白

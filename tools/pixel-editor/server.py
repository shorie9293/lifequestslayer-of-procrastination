#!/usr/bin/env python3
"""八百万ドット絵エディター のローカルサーバー。

- rpg-task リポジトリのルートを静的配信する
  （エディター本体: http://<host>:8390/tools/pixel-editor/ ）
- POST /api/save  {path, png(dataURL), size} で PNG を書き込み、manifest の size を更新する。

起動:  python3 tools/pixel-editor/server.py [--port 8390] [--host 0.0.0.0]
"""
from __future__ import annotations

import argparse
import base64
import json
import pathlib
import threading

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[2]  # rpg-task/
MANIFEST = ROOT / "assets" / "sprites" / "manifest.json"
LOCK = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format, *args):  # 静かに  # noqa: A002
        if "/api/" in (self.path or ""):
            super().log_message(format, *args)

    def _json(self, payload: dict, code: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):  # noqa: N802
        if not self.path.startswith("/api/save"):
            return self._json({"ok": False, "error": "not found"}, 404)
        try:
            length = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(length) or b"{}")
            rel = str(data.get("path") or "")
            png = str(data.get("png") or "")
            size = int(data.get("size") or 0)
            if not rel.startswith("assets/sprites/") or ".." in rel or not rel.endswith(".png"):
                return self._json({"ok": False, "error": "path は assets/sprites/ 配下の .png のみ"}, 400)
            if not png.startswith("data:image/png;base64,"):
                return self._json({"ok": False, "error": "png は data URL であること"}, 400)
            raw = base64.b64decode(png.split(",", 1)[1])
            if len(raw) < 8 or raw[:8] != b"\x89PNG\r\n\x1a\n":
                return self._json({"ok": False, "error": "PNG シグネチャ不正"}, 400)

            target = (ROOT / rel).resolve()
            if ROOT not in target.parents:
                return self._json({"ok": False, "error": "不正パス"}, 400)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)

            if size:
                with LOCK:
                    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
                    for e in man:
                        if e.get("category") and e.get("subcategory") and e.get("filename"):
                            if f"{e['category']}/{e['subcategory']}/{e['filename']}" == rel:
                                e["size"] = f"{size}x{size}"
                                break
                    MANIFEST.write_text(
                        json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                    )
            return self._json({"ok": True, "saved": rel, "bytes": len(raw), "size": size})
        except Exception as exc:  # noqa: BLE001
            return self._json({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, 500)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8390)
    ap.add_argument("--host", default="0.0.0.0")
    args = ap.parse_args()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"ドット絵エディター: http://{args.host}:{args.port}/tools/pixel-editor/  (root={ROOT})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstop")


if __name__ == "__main__":
    main()

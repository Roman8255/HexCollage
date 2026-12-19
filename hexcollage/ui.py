"""Tiny local web UI: edit settings, see a live preview, generate the PNG pages."""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import settings as st
from .core import INPUT_DIR, OUTPUT_DIR, delete_image, generate, layout_info, plan, preview
from .render import list_images

HTML = (Path(__file__).parent / "ui.html").read_text(encoding="utf-8")
LOCK = threading.Lock()


def state() -> dict:
    s = st.load()
    p = plan(s, len(list_images(INPUT_DIR)))
    return {
        "settings": s,
        "papers": list(st.PAPERS),
        "images": len(list_images(INPUT_DIR)),
        "per_page": p["per_page"],
        "pages": p["pages"],
        "rotation": p["rotation"],
        "width": p["width"],
        "height": p["height"],
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "HexCollage"

    def log_message(self, *args):  # quiet
        pass

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _host_ok(self) -> bool:  # blocks DNS-rebinding style access
        return self.headers.get("Host", "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, b"forbidden", "text/plain")
        url = urlparse(self.path)
        try:
            if url.path == "/":
                self._send(200, HTML.encode(), "text/html; charset=utf-8")
            elif url.path == "/api/state":
                self._json(state())
            elif url.path == "/api/layout":
                try:
                    page = int(parse_qs(url.query).get("page", ["1"])[0])
                except ValueError:
                    page = 1
                self._json(layout_info(st.load(), page))
            elif url.path == "/preview.png":
                try:
                    page = int(parse_qs(url.query).get("page", ["1"])[0])
                except ValueError:
                    page = 1
                with LOCK:
                    img = preview(st.load(), page)
                buf = io.BytesIO()
                img.save(buf, "JPEG", quality=88)  # previews only; the generated pages are PNG
                self._send(200, buf.getvalue(), "image/jpeg")
            else:
                self._send(404, b"not found", "text/plain")
        except Exception as e:  # shown in the UI
            self._json({"error": str(e)}, 400)

    def do_POST(self):
        if not self._host_ok() or "application/json" not in self.headers.get("Content-Type", ""):
            return self._send(403, b"forbidden", "text/plain")
        try:
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(min(n, 100_000)) or b"{}")
            if self.path == "/api/settings":
                st.save(st.sanitize(body))
                self._json(state())
            elif self.path == "/api/delete":
                with LOCK:
                    name = str(body.get("name", ""))
                    delete_image(name)
                    s = st.load()
                    s["overrides"].pop(name, None)
                    st.save(st.sanitize(s))
                self._json(state())
            elif self.path == "/api/generate":
                with LOCK:
                    files = generate(st.load(), log=lambda m: None)
                self._json({"files": [f.name for f in files], "output": str(OUTPUT_DIR)})
            elif self.path == "/api/open-output":
                OUTPUT_DIR.mkdir(exist_ok=True)
                if sys.platform == "darwin":
                    subprocess.Popen(["open", str(OUTPUT_DIR)])
                elif os.name == "nt":
                    os.startfile(OUTPUT_DIR)  # type: ignore[attr-defined]
                else:
                    subprocess.Popen(["xdg-open", str(OUTPUT_DIR)])
                self._json({"ok": True})
            else:
                self._send(404, b"not found", "text/plain")
        except Exception as e:
            self._json({"error": str(e)}, 400)


def main() -> None:
    ap = argparse.ArgumentParser(prog="hexcollage-ui", description="HexCollage settings UI")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    except OSError:
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"HexCollage UI: {url}  (Ctrl+C to quit)")
    if not a.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass

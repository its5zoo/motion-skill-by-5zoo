"""Start the loopback-only CutStudy web app. Run with python studio.py."""

import argparse
import json
import mimetypes
import re
import secrets
import tempfile
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import urlsplit

from cutstudy.media import MUSIC, VIDEOS
from cutstudy.render import render
from cutstudy.style import SAFE_NAME, learn, save_json

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PROFILES = DATA / "profiles"
OUTPUT = DATA / "renders"
EXT = VIDEOS | MUSIC | {".srt"}
LOCK = threading.Lock()
STATE = {"status": "idle"}
FILES = {}


def lookup(name):
    if not SAFE_NAME.fullmatch(name) or name.split("-")[0].upper() in (
        "NUL",
        "AUX",
        "PRN",
        "CON",
        "LPT1",
        "COM1",
    ):
        raise ValueError(
            "Use a short profile name with letters, numbers, hyphens or underscores."
        )
    return PROFILES / (name + ".json")


def profiles():
    result = []
    for path in sorted(
        PROFILES.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True
    ):
        p = json.loads(path.read_text(encoding="utf8"))
        result.append(
            dict(
                name=path.stem,
                **{
                    k: v
                    for k, v in p.items()
                    if k not in ["weights", "samples", "color"]
                },
            )
        )
    return result


def change(**values):
    global STATE
    with LOCK:
        STATE = {**STATE, **values}


def file_for(key, extensions):
    if key not in FILES or FILES[key].suffix.lower() not in extensions:
        raise ValueError("Choose the media files again.")
    return FILES[key]


def run_job(payload):
    def tick(text):
        change(message=text)

    try:
        name = payload["name"]
        path = lookup(name)
        files = [file_for(key, VIDEOS) for key in payload["files"]]
        if payload["task"] == "learn":
            if path.exists():
                raise ValueError(
                    "That name is already taken. Choose a new name to keep both profiles."
                )
            model = learn(files, DATA / "cache", tick)
            save_json(path, model)
            change(status="done", message=f"Saved {name}", result={"profile": name})
        else:
            p = json.loads(path.read_text(encoding="utf8"))
            song = file_for(payload["song"], MUSIC) if payload.get("song") else None
            srt = file_for(payload["srt"], {".srt"}) if payload.get("srt") else None
            slug = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3)
            target = OUTPUT / (slug + ".mp4")
            plan = render(p, files, target, payload["options"], song, srt, tick)
            change(
                status="done",
                message="Export complete",
                result={
                    "slug": slug,
                    "frames": plan["frames"],
                    "shots": len(plan["shots"]),
                    "fps": plan["fps"],
                    "notes": plan["notes"],
                    "captions": target.with_suffix(".srt").exists(),
                },
            )
    except Exception as exc:  # noqa: BLE001 - Report errors across the local UI boundary.
        change(status="error", message=str(exc)[:850] or "Unable to finish the job.")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, value, code=200, kind="application/json"):
        if isinstance(value, bytes):
            body = value
        else:
            body = json.dumps(value, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return (
            self.headers.get("Host") == self.server.host
            and self.headers.get("Origin", "http://" + self.server.host)
            == "http://" + self.server.host
        )

    def do_GET(self):
        if not self.local():
            return self.send_error(403)
        route = urlsplit(self.path).path
        if route in ("/", "/style.css", "/app.js"):
            name = route[1:] or "index.html"
            typ = {
                "index.html": "text/html",
                "style.css": "text/css",
                "app.js": "text/javascript",
            }[name]
            return self.reply(
                (ROOT / "web" / name).read_bytes(), kind=typ + "; charset=utf-8"
            )
        if route == "/profiles":
            return self.reply(
                {"profiles": profiles(), "whisper": bool(find_spec("faster_whisper"))}
            )
        if route == "/state":
            return self.reply(STATE)
        m = re.fullmatch(r"/output/(\d{8}-\d{6}-[a-f0-9]{6}\.(?:mp4|srt|json))", route)
        if m and (OUTPUT / m[1]).is_file():
            return self.download(OUTPUT / m[1])
        if route.startswith("/profile/") and SAFE_NAME.fullmatch(route[9:]):
            path = PROFILES / (route[9:] + ".json")
            if path.is_file():
                return self.download(path)
        self.send_error(404)

    def download(self, path):
        size = path.stat().st_size
        match = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        a, b = (
            (0, size - 1)
            if not match
            else (int(match[1]), min(int(match[2] or size - 1), size - 1))
        )
        if a > b:
            return self.send_error(416)
        self.send_response(206 if match else 200)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header(
            "Content-Type",
            mimetypes.guess_type(path.name)[0] or "application/octet-stream",
        )
        if match:
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        with path.open("rb") as f:
            f.seek(a)
            left = b - a + 1
            try:
                while left:
                    buf = f.read(min(1024 * 256, left))
                    if not buf:
                        break
                    self.wfile.write(buf)
                    left -= len(buf)
            except (ConnectionResetError, BrokenPipeError):
                pass

    def do_POST(self):
        global STATE
        if not self.local() or self.headers.get("X-CutStudy") != "local":
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "-1"))
            if self.path == "/upload":
                from urllib.parse import unquote

                name = (
                    unquote(self.headers.get("X-Name", ""))
                    .replace("\\", "/")
                    .split("/")[-1]
                )
                if (
                    not name
                    or Path(name).suffix.lower() not in EXT
                    or not 0 < size <= 32 * 1024**3
                ):
                    raise ValueError(
                        "Choose a non-empty video, music or SRT file up to 32 GB."
                    )
                clean = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
                key = secrets.token_hex(12)
                path = self.server.session / key / ("input-" + clean)
                path.parent.mkdir()
                with path.open("xb") as f:
                    while size > 0:
                        data = self.rfile.read(min(size, 1024**2))
                        if not data:
                            raise ValueError("File transfer interrupted.")
                        f.write(data)
                        size -= len(data)
                FILES[key] = path
                return self.reply({"id": key})
            if self.path != "/job" or not 0 < size <= 1024**2:
                return self.send_error(404)
            payload = json.loads(self.rfile.read(size))
            if payload.get("task") not in ("learn", "render"):
                raise ValueError("Unknown task.")
            with LOCK:
                if STATE["status"] == "working":
                    return self.reply({"error": "Another job is running."}, 409)
                STATE = {"status": "working", "message": "Starting"}
            threading.Thread(target=run_job, args=(payload,), daemon=True).start()
            return self.reply({"ok": True})
        except Exception as exc:  # noqa: BLE001 - Report errors across the local UI boundary.
            self.reply({"error": str(exc)}, 400)


def serve():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=7864)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with (
        tempfile.TemporaryDirectory(prefix="cutstudy-") as tmp,
        ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server,
    ):
        server.session = Path(tmp)
        server.host = f"127.0.0.1:{server.server_port}"
        url = "http://" + server.host
        print(f"CutStudy is ready at {url}. Stop with Ctrl+C.", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Stopped.")


if __name__ == "__main__":
    serve()

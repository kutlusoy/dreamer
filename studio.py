"""Loopback-only Dreamer editor. Run python studio.py."""
import argparse
import json
import math
import shutil
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import dreamer
import native
import sys
import score

export_lock = threading.Lock()


class Studio(BaseHTTPRequestHandler):
    def log_request(self, *args):
        pass

    def send(self, data, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        self.send(Path(__file__).with_name("studio.html").read_bytes(), "text/html; charset=utf-8")

    def do_POST(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (self.headers.get("Host") != host or self.headers.get("Origin") != "http://" + host
                or self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 500000:
                raise ValueError("Invalid request size")
            req = json.loads(self.rfile.read(size))
            if self.path == "/plan":
                if req.get("model"):
                    d = score.generate(req["prompt"], req["model"])
                elif "prompt" in req:
                    d = dreamer.plan(req["prompt"])
                else:
                    d = req["project"]
                dreamer.validate(d)
                d.setdefault("score", score.default())
                return self.send(json.dumps(dict(project=d, ops=dreamer.OPERATORS)).encode(),
                                 "application/json")
            d = req["project"]
            dreamer.validate(d)
            if self.path == "/frame":
                t = float(req["time"])
                if not math.isfinite(t) or not 0 <= t < d["seconds"]:
                    raise ValueError("Invalid time")
                return self.send(dreamer.frame(d, 480, 270, t), "application/octet-stream")
            with tempfile.TemporaryDirectory() as tmp:
                if self.path == "/audio":
                    path = Path(tmp)/"track.wav"
                    dreamer.soundtrack(d, path)
                    return self.send(path.read_bytes(), "audio/wav")
                if self.path not in ("/export", "/native"):
                    return self.send_error(404)
                if not export_lock.acquire(False):
                    return self.send(b"Another export is running", "text/plain", 409)
                try:
                    if self.path == "/native":
                        target = req.get("target", "host")
                        if target not in ("host", "windows"):
                            raise ValueError("Invalid target")
                        ext = ".exe" if target == "windows" or sys.platform == "win32" else ""
                        path = Path(tmp)/("dreamer" + ext)
                        native.build(d, path, target)
                    else:
                        path = Path(tmp)/"dreamer.mp4"
                        dreamer.render(d, path)
                    with path.open("rb") as stream:
                        self.send_response(200)
                        self.send_header("Content-Type", "video/mp4" if path.suffix == ".mp4"
                                         else "application/octet-stream")
                        self.send_header("Content-Disposition", f'attachment; filename="{path.name}"')
                        self.send_header("Content-Length", str(path.stat().st_size))
                        self.end_headers()
                        shutil.copyfileobj(stream, self.wfile)
                finally:
                    export_lock.release()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError) as exc:
            self.send(str(exc).encode(), "text/plain", 400)
        except (OSError, RuntimeError) as exc:
            self.send(str(exc).encode(), "text/plain", 500)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    server = ThreadingHTTPServer(("127.0.0.1", parser.parse_args().port), Studio)
    print(f"Dreamer Studio • http://127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()

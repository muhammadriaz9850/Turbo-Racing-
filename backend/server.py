"""Turbo Racing backend: serves the frontend and a leaderboard API. Standard library only."""
import json
import math
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT.parent / "docs"
CARS = {"Falcon GT", "Viper RS", "Comet X", "Drift King"}
MIN_TIME, MAX_TIME, KEEP = 30.0, 3600.0, 10


class ScoreStore:
    def __init__(self, path):
        self._path = Path(path)
        self._lock = threading.Lock()

    def top(self):
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def add(self, entry):
        with self._lock:
            scores = sorted(self.top() + [entry], key=lambda s: s["time"])[:KEEP]
            temp = self._path.with_suffix(".tmp")
            temp.write_text(json.dumps(scores), encoding="utf-8")
            temp.replace(self._path)
            return scores


def validate(data):
    """Return a clean entry or raise ValueError."""
    if not isinstance(data, dict):
        raise ValueError("object expected")
    name, time, car = data.get("name"), data.get("time"), data.get("car")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name required")
    if (isinstance(time, bool) or not isinstance(time, (int, float))
            or not math.isfinite(time) or not MIN_TIME <= time <= MAX_TIME):
        raise ValueError("invalid time")
    if not isinstance(car, str) or car not in CARS:
        raise ValueError("unknown car")
    return {"name": name.strip()[:16], "time": round(time, 2), "car": car}


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}
    store = ScoreStore(os.environ.get("SCORES_FILE", ROOT / "scores.json"))

    def end_headers(self):
        # Lets a GitHub Pages frontend call a separately hosted backend.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def _json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if self.path == "/api/scores":
            self._json(200, self.store.top())
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != "/api/scores":
            self._json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 1000:
                raise ValueError("bad length")
            entry = validate(json.loads(self.rfile.read(length)))
        except ValueError as error:
            self._json(400, {"error": str(error)})
            return
        self._json(200, self.store.add(entry))


def main():
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0" if "PORT" in os.environ else "127.0.0.1")
    server = ThreadingHTTPServer((host, port), partial(Handler, directory=str(FRONTEND)))
    print(f"Turbo Racing running at http://localhost:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()

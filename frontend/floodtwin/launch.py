"""Local-only replay server. NumPy/Numba are loaded only in simulation workers."""

import os, sys, subprocess, json, webbrowser, threading, uuid, time
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.chdir(Path(__file__).resolve().parent)
lock = threading.Lock()
jobs = {}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory="web", **kw)

    def respond(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/jobs/"):
            key = self.path.split("/")[-1]
            with lock:
                if key not in jobs:
                    return self.respond({}, 404)
                job = jobs[key]
                status = job.poll()
            return self.respond(
                dict(
                    status=(
                        "running"
                        if status is None
                        else "complete" if status == 0 else "stopped"
                    ),
                    progress=(
                        Path("results/" + key + ".txt").read_text()
                        if Path("results/" + key + ".txt").exists()
                        else "Preparing"
                    ),
                )
            )
        super().do_GET()

    def do_POST(self):
        if (
            self.headers.get("Host") != address
            or self.headers.get("Origin") != "http://" + address
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.respond({}, 403)
        with lock:
            if self.path.startswith("/cancel/"):
                j = jobs.get(self.path.split("/")[-1])
                if j and j.poll() is None:
                    j.terminate()
                return self.respond({})
            if self.path != "/jobs":
                return self.respond({}, 404)
            if any(j.poll() is None for j in jobs.values()):
                return self.respond(dict(error="Another run is active."), 409)
            try:
                n = int(self.headers["Content-Length"])
                if not 0<n<4096: raise ValueError
                cfg = json.loads(self.rfile.read(n))
                points=cfg.pop("points",[])
                if not isinstance(points,list) or len(points)>30 or any(not isinstance(v,list) or len(v)!=2 or type(v[0])!=int or v[0] not in [1,2,4] or type(v[1])!=int or not 0<=v[1]<111000 for v in points):raise ValueError
                if points and sum(set(v[0] for v in points))!=cfg['mask']:raise ValueError
                limits = dict(
                    budget=(0,10000),soil=(0,2),pattern=(0,2),
                    rate=(0, 150),
                    minutes=(1, 60),
                    mask=(0, 7),
                    capacity=(1, 30),
                    depth=(1, 50),
                    extra=(1, 60),
                )
                if set(cfg) != set(limits) or not all(
                    type(cfg[k]) is int and lo <= cfg[k] <= hi
                    for k, (lo, hi) in limits.items()
                ):
                    raise ValueError
                if cfg['pattern'] and cfg['rate']>100: raise ValueError
            except Exception:
                return self.respond(dict(error="Check the parameter ranges."), 400)
            cfg["points"]=points
            key = "run" + uuid.uuid4().hex[:12]
            jobs[key] = subprocess.Popen(
                [sys.executable, "worker.py", key, json.dumps(cfg)]
            )
            return self.respond(dict(key=key))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    address = "127.0.0.1:" + str(server.server_port)
    print("http://" + address, flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open("http://" + address)
    try:
        server.serve_forever()
    finally:
        for j in jobs.values():
            if j.poll() is None:
                j.terminate()

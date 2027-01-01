"""Time full builds, then measure the static catalog in headless Chrome over loopback."""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter
from test_site import ROOT, synthetic
from build_site import build


def measure(size, target):
    index = ROOT/"registry/index.json"
    if size:
        index = target/"fixture.json"
        index.write_text(json.dumps(synthetic(size)), encoding="utf8")
    start = perf_counter()
    site = build(index, output=target/"preview")
    print("build seconds", round(perf_counter()-start,3), "index bytes", (site/"search.json").stat().st_size, flush=True)

    class Quiet(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,directory=site.parent,**kwargs)

        def log_message(self,*args):
            pass

    with ThreadingHTTPServer(("127.0.0.1",0), Quiet) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(["node", ROOT/"tests/measure.cjs", str(server.server_port), str(size)], check=True)
        finally:
            server.shutdown()


if __name__ == "__main__":
    for size in (0,100,1000):
        with TemporaryDirectory() as name:
            measure(size, Path(name))

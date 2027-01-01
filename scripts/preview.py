"""Serve just the generated project site on loopback, including the real 404 page."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, unquote
from build_site import ROOT, URL, build


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT/"_preview", **kwargs)

    def list_directory(self, path):
        self.send_error(404)

    def send_head(self):
        if not unquote(urlsplit(self.path).path).startswith("/MesoHub/"):
            self.send_error(404)
            return
        return super().send_head()

    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        body = (ROOT/"_preview/MesoHub/404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


if __name__ == "__main__":
    build(ROOT/"registry/index.json", URL)
    with ThreadingHTTPServer(("127.0.0.1",8000), Preview) as server:
        print("Preview at http://127.0.0.1:8000/MesoHub/", flush=True)
        server.serve_forever()

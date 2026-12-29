"""Plain HTTP test server on port 80 serving $GVM_CFG/pages.json ({"host/path": {"status": 200, "body": "..."}}); re-read per request."""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
CFG = Path(os.environ["GVM_CFG"])


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        pages = json.loads((CFG / "pages.json").read_text()) if (CFG / "pages.json").exists() else {}
        page = pages.get(host + self.path) or {"status": 404, "body": "not found"}
        body = page["body"].encode()
        self.send_response(page.get("status", 200))
        self.send_header("Content-Type", page.get("ctype", "text/html; charset=utf-8"))
        self.send_header("Content-Length", str(len(body)))
        if "location" in page:
            self.send_header("Location", page["location"])
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *a):
        print("REQ", self.headers.get("Host"), fmt % a, flush=True)


ThreadingHTTPServer(("127.0.0.1", 80), H).serve_forever()

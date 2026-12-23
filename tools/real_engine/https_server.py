"""Local HTTPS test server (port 443, test CA) serving pages from $GVM_CFG/pages.json: {"host/path": {"status": 200, "body": "..."}}.
Hosts are mapped to 127.0.0.1 in /etc/hosts by the test setup. Re-read on every request, so scenarios can change pages live."""
import json, os, ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CFG = Path(os.environ["GVM_CFG"])
TLS = Path(os.environ.get("POI_TLS", CFG.parent / "tls"))


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        pages = json.loads((CFG / "pages.json").read_text()) if (CFG / "pages.json").exists() else {}
        page = pages.get(host + self.path)
        if page is None:
            page = {"status": 404, "body": "not found"}
        body = page["body"].encode()
        self.send_response(page.get("status", 200))
        self.send_header("Content-Type", page.get("ctype", "text/html; charset=utf-8"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *a):
        print("REQ", fmt % a, flush=True)


ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(TLS / "srv.crt", TLS / "srv.key")
class S(ThreadingHTTPServer):
    def get_request(self):
        sock, addr = self.socket.accept()                 # raw TCP: the listener is NOT wrapped, so we can see failed handshakes
        print("TCP", addr, flush=True)
        try:
            return ctx.wrap_socket(sock, server_side=True), addr
        except Exception as e:
            print("TLS-ERR", repr(e), flush=True)
            sock.close()
            raise OSError("handshake failed")


srv = S(("127.0.0.1", 443), H)
srv.serve_forever()

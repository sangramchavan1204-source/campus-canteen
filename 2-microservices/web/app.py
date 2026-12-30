"""WEB service. It shows the website and passes each request to the right service."""
import json, os, signal, socket, sys, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
VERSION = os.getenv("VERSION", "v1")
SERVER = socket.gethostname()
SERVICES = {
    "menu": os.getenv("MENU_URL", "http://menu:8080"),
    "orders": os.getenv("ORDERS_URL", "http://orders:8080"),
    "payment": os.getenv("PAYMENT_URL", "http://payment:8080"),
}


class Web(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def forward(self, service, path, data=None):
        try:
            with urllib.request.urlopen(SERVICES[service] + path, data, timeout=5) as answer:
                self.reply(answer.status, answer.read())
        except urllib.error.HTTPError as error:
            self.reply(error.code, error.read())
        except OSError:
            self.reply(503, {"message": f"The {service} service is down"})

    def do_GET(self):
        if self.path == "/health":
            self.reply(200, {"server": SERVER, "version": VERSION})
        elif self.path == "/":
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"), "rb") as f:
                self.reply(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/api/info":
            self.reply(200, {"style": "Microservices"})
        elif self.path == "/api/menu":
            self.forward("menu", "/menu")
        elif self.path in ("/api/status/menu", "/api/status/orders", "/api/status/payment"):
            self.forward(self.path.split("/")[-1], "/health")
        else:
            self.reply(404, {"message": "Not found"})

    def do_POST(self):
        if self.path != "/api/orders":
            return self.reply(404, {"message": "Not found"})
        self.forward("orders", "/orders", self.rfile.read(int(self.headers.get("Content-Length", 0))))

    def log_message(self, *args):
        pass  # keep the logs clean for the demo


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(f"INFO  web {VERSION} starting...", flush=True)
    time.sleep(float(os.getenv("STARTUP_SECONDS", "5")))  # real apps take time to start
    server = ThreadingHTTPServer(("", PORT), Web)
    print(f"INFO  web {VERSION} ready on port {PORT}", flush=True)
    server.serve_forever()

"""PAYMENT service. It only takes payments."""
import json, os, signal, socket, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
VERSION = os.getenv("VERSION", "v1")
SERVER = socket.gethostname()


class Payment(BaseHTTPRequestHandler):
    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self.reply(200, {"server": SERVER, "version": VERSION})
        else:
            self.reply(404, {"message": "Not found"})

    def do_POST(self):
        if self.path != "/pay":
            return self.reply(404, {"message": "Not found"})
        payment = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        if payment["coupon"].upper() == "CRASH":  # pretend bug: this coupon kills the program
            print("FATAL payment code crashed on coupon CRASH", flush=True)
            os._exit(1)
        print(f"INFO  payment of Rs {payment['amount']} successful", flush=True)
        self.reply(200, {"message": "Paid"})

    def log_message(self, *args):
        pass  # keep the logs clean for the demo


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(f"INFO  payment {VERSION} starting...", flush=True)
    time.sleep(float(os.getenv("STARTUP_SECONDS", "5")))  # real apps take time to start
    server = ThreadingHTTPServer(("", PORT), Payment)
    print(f"INFO  payment {VERSION} ready on port {PORT}", flush=True)
    server.serve_forever()

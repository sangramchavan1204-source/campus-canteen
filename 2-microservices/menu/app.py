"""MENU service. It only knows the dishes and prices."""
import json, os, signal, socket, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
VERSION = os.getenv("VERSION", "v1")
SERVER = socket.gethostname()


def get_menu():
    items = [
        {"id": 1, "name": "Vada Pav", "price": 20},
        {"id": 2, "name": "Masala Dosa", "price": 60},
        {"id": 3, "name": "Cutting Chai", "price": 10},
    ]
    if VERSION == "v2":
        items.append({"id": 4, "name": "Cold Coffee", "price": 50})
    return items


class Menu(BaseHTTPRequestHandler):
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
        elif self.path == "/menu":
            self.reply(200, {"items": get_menu()})
        else:
            self.reply(404, {"message": "Not found"})

    def log_message(self, *args):
        pass  # keep the logs clean for the demo


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(f"INFO  menu {VERSION} starting...", flush=True)
    time.sleep(float(os.getenv("STARTUP_SECONDS", "5")))  # real apps take time to start
    server = ThreadingHTTPServer(("", PORT), Menu)
    print(f"INFO  menu {VERSION} ready on port {PORT}", flush=True)
    server.serve_forever()

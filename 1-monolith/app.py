"""Campus Canteen - MONOLITH. Menu, orders and payment all live in this one program."""
import json, os, random, signal, socket, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.getenv("PORT", "8080"))
VERSION = os.getenv("VERSION", "v1")
SERVER = socket.gethostname()


# ---------- MENU ----------
def get_menu():
    items = [
        {"id": 1, "name": "Vada Pav", "price": 20},
        {"id": 2, "name": "Masala Dosa", "price": 60},
        {"id": 3, "name": "Cutting Chai", "price": 10},
    ]
    if VERSION == "v2":
        items.append({"id": 4, "name": "Cold Coffee", "price": 50})
    return items


# ---------- PAYMENT ----------
def pay(amount, coupon):
    if coupon.upper() == "CRASH":  # pretend bug: this coupon kills the program
        print("FATAL payment code crashed on coupon CRASH", flush=True)
        os._exit(1)
    print(f"INFO  payment of Rs {amount} successful", flush=True)


# ---------- ORDERS ----------
def place_order(item_id, coupon):
    item = next((i for i in get_menu() if i["id"] == item_id), None)
    if item is None:
        return 404, {"message": "Item not found"}
    pay(item["price"], coupon)
    number = random.randint(1000, 9999)
    print(f"INFO  order {number} placed: {item['name']}", flush=True)
    return 200, {"message": f"Order {number} confirmed: {item['name']}, Rs {item['price']} paid"}


# ---------- WEBSITE ----------
class App(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"), "rb") as f:
                self.reply(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/api/info":
            self.reply(200, {"style": "Monolith"})
        elif self.path == "/api/menu":
            self.reply(200, {"items": get_menu()})
        elif self.path in ("/api/status/menu", "/api/status/orders", "/api/status/payment"):
            self.reply(200, {"server": SERVER, "version": VERSION})
        else:
            self.reply(404, {"message": "Not found"})

    def do_POST(self):
        if self.path != "/api/orders":
            return self.reply(404, {"message": "Not found"})
        try:
            order = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            item_id, coupon = order["item_id"], str(order.get("coupon", ""))
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"message": "Invalid order"})
        self.reply(*place_order(item_id, coupon))

    def log_message(self, *args):
        pass  # keep the logs clean for the demo


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(f"INFO  canteen {VERSION} starting...", flush=True)
    time.sleep(float(os.getenv("STARTUP_SECONDS", "5")))  # real apps take time to start
    server = ThreadingHTTPServer(("", PORT), App)
    print(f"INFO  canteen {VERSION} ready on port {PORT}", flush=True)
    server.serve_forever()

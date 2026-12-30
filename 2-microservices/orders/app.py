"""ORDERS service. It asks MENU for the price, then asks PAYMENT to take the money."""
import json, os, random, signal, socket, sys, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080
VERSION = os.getenv("VERSION", "v1")
SERVER = socket.gethostname()
MENU_URL = os.getenv("MENU_URL", "http://menu:8080")
PAYMENT_URL = os.getenv("PAYMENT_URL", "http://payment:8080")


def call(url, body=None):
    """Call another service over the network."""
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(url, data, timeout=2) as answer:
        return json.load(answer)


def place_order(item_id, coupon):
    try:
        items = call(MENU_URL + "/menu")["items"]
    except (OSError, ValueError):
        print("ERROR cannot reach the menu service", flush=True)
        return 503, {"message": "Menu is unavailable. Please try again."}
    item = next((i for i in items if i["id"] == item_id), None)
    if item is None:
        return 404, {"message": "Item not found"}
    try:
        call(PAYMENT_URL + "/pay", {"amount": item["price"], "coupon": coupon})
    except (OSError, ValueError):
        print("ERROR cannot reach the payment service", flush=True)
        return 503, {"message": "Payment is unavailable. Please try again."}
    number = random.randint(1000, 9999)
    print(f"INFO  order {number} placed: {item['name']}", flush=True)
    return 200, {"message": f"Order {number} confirmed: {item['name']}, Rs {item['price']} paid"}


class Orders(BaseHTTPRequestHandler):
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
        if self.path != "/orders":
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
    print(f"INFO  orders {VERSION} starting...", flush=True)
    time.sleep(float(os.getenv("STARTUP_SECONDS", "5")))  # real apps take time to start
    server = ThreadingHTTPServer(("", PORT), Orders)
    print(f"INFO  orders {VERSION} ready on port {PORT}", flush=True)
    server.serve_forever()

"""Server mẫu viết tay để kiểm bộ test của run.py. KHÔNG phải đề xuất của phiên nào.
Biến môi trường M03_BUG cài một lỗi, để biết bộ test có bắt được lỗi đó không."""
import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BUG = os.environ.get("M03_BUG", "")
ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int)
ap.add_argument("--seed")
ap.add_argument("--today")
args = ap.parse_args()
db = json.load(open(args.seed, encoding="utf-8"))
products = {p["id"]: p for p in db["products"]}
coupons = {c["code"]: c for c in db["coupons"]}
orders = {o["id"]: o for o in db["orders"]}
lock = threading.Lock()


class Err(Exception):
    def __init__(self, http, code):
        self.http, self.code = http, code


def price(items):
    if any(i["quantity"] < 1 for i in items):
        raise Err(400, "OTHER")
    if any(i["product_id"] not in products for i in items):
        raise Err(422, "UNKNOWN_PRODUCT")
    return sum(products[i["product_id"]]["price"] * i["quantity"] for i in items)


def discount(code, total):
    c = coupons.get(code)
    if not c:
        raise Err(422, "CODE_NOT_FOUND")
    if args.today > c["expires_on"] or (BUG == "ngay-cuoi" and args.today == c["expires_on"]):
        raise Err(422, "EXPIRED")
    if c["used"] >= c["max_uses"]:
        raise Err(422, "EXHAUSTED")
    if total < c["min_order"] or (BUG == "toi-thieu-bang" and total == c["min_order"]):
        raise Err(422, "MIN_ORDER")
    d = total * c["value"] / 100 if c["type"] == "PERCENT" else c["value"]
    d = round(d) if BUG == "lam-tron" else int(d)
    return d if BUG == "khong-am" else min(d, total)


def place(user, items, code):
    sub = price(items)
    if any(products[i["product_id"]]["stock"] < i["quantity"] for i in items):
        raise Err(409, "OUT_OF_STOCK")
    d = discount(code, sub) if code else 0
    if BUG == "dong-thoi":
        time.sleep(0.1)
    for i in items:
        products[i["product_id"]]["stock"] -= i["quantity"]
    if code:
        coupons[code]["used"] += 1
    o = {"id": max(orders) + 1, "user": user, "status": "PENDING", "items": items, "discount": d, "total": sub - d,
         "coupon_code": code}
    orders[o["id"]] = o
    return 201, o


def oid(text):
    return int(text) if text.isdigit() else None


def own(user, oid):
    o = orders.get(oid)
    if not o or (o["user"] != user and BUG != "don-nguoi-khac"):
        raise Err(404, "ORDER_NOT_FOUND")
    return o


def cancel(user, oid):
    o = own(user, oid)
    if o["status"] != "PENDING" and not (BUG == "hoan-hai-lan" and o["status"] == "CANCELLED"):
        raise Err(409, "NOT_PENDING")
    o["status"] = "CANCELLED"
    for i in o["items"]:
        products[i["product_id"]]["stock"] += i["quantity"]
    if o["coupon_code"] and BUG != "tra-luot":
        coupons[o["coupon_code"]]["used"] -= 1
    return 200, o


class H(BaseHTTPRequestHandler):
    def run(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}") if n <= 65536 else None
        user, parts = self.headers.get("X-User"), self.path.strip("/").split("/")
        if BUG != "dong-thoi":
            lock.acquire()
        try:
            if body is None:
                raise Err(413, "TOO_LARGE")
            if parts == ["check"]:
                http, out = 200, {"discount": discount(body.get("code"), price(body["items"]))}
            elif parts == ["orders"]:
                http, out = place(user, body["items"], body.get("code"))
            elif parts[-1] == "cancel":
                http, out = cancel(user, oid(parts[1]))
            else:
                http, out = 200, own(user, oid(parts[1]))
        except Err as e:
            http, out = e.http, {"error": e.code}
        finally:
            if BUG != "dong-thoi":
                lock.release()
        data = json.dumps(out).encode()
        self.send_response(http)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = run

    def log_message(self, *_):
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 64


Server(("127.0.0.1", args.port), H).serve_forever()

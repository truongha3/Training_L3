#!/usr/bin/env python3
"""Bản chạy thử API mã giảm giá và hủy đơn của Laptopshop (xem API.md)."""
import argparse
import json
import re
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_BODY = 64 * 1024
MAX_LINES = 100
PAYMENT_METHODS = ("COD", "BANK_TRANSFER")
RECIPIENT_FIELDS = ("name", "phone", "address")


class ApiError(Exception):
    def __init__(self, http, code, message):
        super().__init__(message)
        self.http = http
        self.code = code
        self.message = message


def discount(coupon, total, today):
    """Số tiền được giảm (spec coupon.md), đơn vị đồng."""
    if today > date.fromisoformat(coupon["expires_on"]):
        raise ApiError(422, "EXPIRED", "Mã đã hết hạn ngày %s." % coupon["expires_on"])
    if total < coupon["min_order"]:
        raise ApiError(422, "MIN_ORDER", "Đơn chưa đạt mức tối thiểu %d đồng." % coupon["min_order"])
    if coupon["type"] == "PERCENT":
        amount = total * coupon["value"] // 100  # số nguyên: làm tròn xuống
    else:
        amount = coupon["value"]
    return min(amount, total)


def normalize_code(code):
    if not isinstance(code, str):
        raise ApiError(400, "INVALID_REQUEST", "coupon_code phải là chuỗi.")
    return code.strip().upper()


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def parse_items(raw):
    """Trả về {product_id: tổng số lượng}; các dòng trùng sản phẩm được gộp."""
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_LINES:
        raise ApiError(400, "INVALID_REQUEST", "items phải có từ 1 đến %d dòng." % MAX_LINES)
    quantities = {}
    for line in raw:
        if not (isinstance(line, dict) and is_int(line.get("product_id"))
                and is_int(line.get("quantity")) and line["quantity"] >= 1):
            raise ApiError(400, "INVALID_REQUEST",
                           "Mỗi dòng cần product_id nguyên và quantity nguyên >= 1.")
        pid = line["product_id"]
        quantities[pid] = quantities.get(pid, 0) + line["quantity"]
    return quantities


def parse_recipient(raw):
    if raw is None:
        return None
    if not (isinstance(raw, dict)
            and all(isinstance(raw.get(f), str) and raw[f].strip() for f in RECIPIENT_FIELDS)):
        raise ApiError(400, "INVALID_REQUEST", "recipient cần name, phone, address khác rỗng.")
    return {f: raw[f].strip() for f in RECIPIENT_FIELDS}


class Store:
    """Dữ liệu trong bộ nhớ. Một khóa chung bọc mọi thao tác đọc và ghi."""

    def __init__(self, seed, today):
        self.today = today
        self.lock = threading.Lock()
        self.products = {p["id"]: dict(p) for p in seed.get("products", [])}
        self.coupons = {c["code"].strip().upper(): dict(c) for c in seed.get("coupons", [])}
        self.orders = {}
        seeded_sold = {}
        for raw in seed.get("orders", []):
            items = []
            for line in raw["items"]:
                pid, qty = line["product_id"], line["quantity"]
                product = self.products[pid]
                price = line.get("unit_price", product["price"])
                items.append(self._line(pid, product["name"], price, qty))
                if raw["status"] != "CANCELLED":
                    seeded_sold[pid] = seeded_sold.get(pid, 0) + qty
            order = dict(raw, items=items)
            order.setdefault("recipient", None)
            order.setdefault("payment_method", "COD")
            self.orders[order["id"]] = order
        for pid, product in self.products.items():
            product.setdefault("sold", seeded_sold.get(pid, 0))
        self.next_id = max(self.orders, default=0) + 1

    @staticmethod
    def _line(pid, name, price, qty):
        return {"product_id": pid, "name": name, "unit_price": price,
                "quantity": qty, "line_total": price * qty}

    @staticmethod
    def _view(order):
        return {
            "id": order["id"],
            "status": order["status"],
            "items": [dict(line) for line in order["items"]],
            "recipient": order["recipient"],
            "payment": {"method": order["payment_method"]},
            "subtotal": order["subtotal"],
            "coupon_code": order["coupon_code"],
            "discount": order["discount"],
            "total": order["total"],
        }

    def _price(self, quantities):
        lines = []
        for pid, qty in quantities.items():
            product = self.products.get(pid)
            if product is None:
                raise ApiError(422, "PRODUCT_NOT_FOUND", "Không có sản phẩm %d." % pid)
            lines.append(self._line(pid, product["name"], product["price"], qty))
        return lines, sum(line["line_total"] for line in lines)

    def _apply_coupon(self, code, subtotal):
        coupon = self.coupons.get(code)
        if coupon is None or not coupon.get("active", True):
            raise ApiError(422, "CODE_NOT_FOUND", "Mã giảm giá không tồn tại.")
        amount = discount(coupon, subtotal, self.today)
        if coupon["used"] >= coupon["max_uses"]:
            raise ApiError(422, "EXHAUSTED", "Mã đã hết lượt sử dụng.")
        return coupon, amount

    def check(self, body):
        code = normalize_code(body.get("coupon_code"))
        quantities = parse_items(body.get("items"))
        with self.lock:
            _, subtotal = self._price(quantities)
            _, amount = self._apply_coupon(code, subtotal)
        return {"coupon_code": code, "subtotal": subtotal,
                "discount": amount, "total": subtotal - amount}

    def place(self, user, body):
        quantities = parse_items(body.get("items"))
        code = body.get("coupon_code")
        if code is not None:
            code = normalize_code(code)
        recipient = parse_recipient(body.get("recipient"))
        method = body.get("payment_method", "COD")
        if method not in PAYMENT_METHODS:
            raise ApiError(400, "INVALID_REQUEST",
                           "payment_method phải là COD hoặc BANK_TRANSFER.")
        # Kiểm tra và ghi trong cùng một lần giữ khóa: không bán quá kho, không vượt lượt.
        with self.lock:
            lines, subtotal = self._price(quantities)
            for line in lines:
                if line["quantity"] > self.products[line["product_id"]]["stock"]:
                    raise ApiError(409, "OUT_OF_STOCK", "%s không đủ hàng." % line["name"])
            coupon, amount = None, 0
            if code is not None:
                coupon, amount = self._apply_coupon(code, subtotal)
            # Mọi kiểm tra đã qua, từ đây mới thay đổi dữ liệu.
            for line in lines:
                product = self.products[line["product_id"]]
                product["stock"] -= line["quantity"]
                product["sold"] += line["quantity"]
            if coupon is not None:
                coupon["used"] += 1
            order = {"id": self.next_id, "user": user, "status": "PENDING", "items": lines,
                     "recipient": recipient, "payment_method": method, "subtotal": subtotal,
                     "coupon_code": code, "discount": amount, "total": subtotal - amount}
            self.orders[order["id"]] = order
            self.next_id += 1
            return self._view(order)

    def _own_order(self, user, order_id):
        """Đơn của người khác trả lỗi y hệt đơn không tồn tại."""
        order = self.orders.get(order_id)
        if order is None or order["user"] != user:
            raise ApiError(404, "ORDER_NOT_FOUND", "Không tìm thấy đơn hàng.")
        return order

    def get(self, user, order_id):
        with self.lock:
            return self._view(self._own_order(user, order_id))

    def cancel(self, user, order_id):
        with self.lock:
            order = self._own_order(user, order_id)
            if order["status"] != "PENDING":
                raise ApiError(409, "NOT_PENDING", "Chỉ hủy được đơn đang PENDING.")
            order["status"] = "CANCELLED"
            for line in order["items"]:
                product = self.products[line["product_id"]]
                product["stock"] += line["quantity"]
                product["sold"] -= line["quantity"]
            code = order["coupon_code"]
            coupon = self.coupons.get(code.upper()) if code else None
            if coupon is not None and coupon["used"] > 0:
                coupon["used"] -= 1
            return self._view(order)


ROUTES = (
    ("POST", re.compile(r"/coupons/check"), "check"),
    ("POST", re.compile(r"/orders"), "place"),
    ("GET", re.compile(r"/orders/([^/]+)"), "get"),
    ("POST", re.compile(r"/orders/([^/]+)/cancel"), "cancel"),
)


class Handler(BaseHTTPRequestHandler):
    timeout = 30

    def do_GET(self):
        self._handle()

    do_POST = do_PUT = do_PATCH = do_DELETE = do_GET

    def _handle(self):
        try:
            status, payload = self._dispatch()
        except ApiError as e:
            status, payload = e.http, {"error": {"code": e.code, "message": e.message}}
        except Exception as e:  # lỗi ngoài dự kiến vẫn trả JSON
            self.log_error("%r", e)
            status, payload = 500, {"error": {"code": "INTERNAL", "message": "Lỗi máy chủ."}}
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0:
            raise ApiError(400, "INVALID_REQUEST", "Content-Length không hợp lệ.")
        if length > MAX_BODY:
            raise ApiError(413, "BODY_TOO_LARGE", "Body quá lớn.")
        return self.rfile.read(length)

    @staticmethod
    def _parse_json(raw):
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError):
            body = None
        if not isinstance(body, dict):
            raise ApiError(400, "INVALID_REQUEST", "Body phải là một JSON object.")
        return body

    def _dispatch(self):
        raw = self._read_body()
        path = self.path.split("?", 1)[0]
        matches = [(m, name, path_match) for m, pattern, name in ROUTES
                   for path_match in [pattern.fullmatch(path)] if path_match]
        if not matches:
            raise ApiError(404, "NOT_FOUND", "Không có đường dẫn này.")
        for method, name, path_match in matches:
            if method == self.command:
                break
        else:
            raise ApiError(405, "METHOD_NOT_ALLOWED", "Method không được hỗ trợ.")
        user = (self.headers.get("X-User") or "").strip()
        if not user:
            raise ApiError(401, "UNAUTHENTICATED", "Thiếu header X-User.")
        store = self.server.store
        if name == "check":
            return 200, store.check(self._parse_json(raw))
        if name == "place":
            return 201, store.place(user, self._parse_json(raw))
        text = path_match.group(1)
        order_id = int(text) if re.fullmatch(r"[0-9]{1,18}", text) else None
        action = store.get if name == "get" else store.cancel
        return 200, action(user, order_id)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument("--today", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    with open(args.seed, encoding="utf-8") as f:
        seed = json.load(f)
    server = Server(("127.0.0.1", args.port), Handler)
    server.store = Store(seed, args.today)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

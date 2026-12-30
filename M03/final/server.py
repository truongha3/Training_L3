#!/usr/bin/env python3
"""Bản chạy thử API mã giảm giá và hủy đơn của Laptopshop (xem API.md)."""
import argparse
import json
import re
import threading
import traceback
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_BODY = 64 * 1024
PAYMENT_METHODS = ("COD", "BANK_TRANSFER")


class ApiError(Exception):
    def __init__(self, http, code, message, **extra):
        super().__init__(message)
        self.http = http
        self.body = {"error": dict(code=code, message=message, **extra)}


def invalid(message):
    return ApiError(400, "INVALID_REQUEST", message)


class CouponService:
    @staticmethod
    def check_expiry(coupon, today):
        # Dùng được đến hết ngày hết hạn.
        if today > date.fromisoformat(coupon["expires_on"]):
            raise ApiError(422, "EXPIRED", "Mã giảm giá đã hết hạn.")

    @staticmethod
    def discount(coupon, total, today):
        """Số tiền được giảm (đồng). Chỉ dùng số nguyên."""
        CouponService.check_expiry(coupon, today)
        if total < coupon["min_order"]:
            raise ApiError(422, "MIN_ORDER", "Đơn chưa đạt mức tối thiểu của mã.",
                           min_order=coupon["min_order"], subtotal=total)
        if coupon["type"] == "PERCENT":
            amount = total * coupon["value"] // 100
        else:
            amount = coupon["value"]
        return min(amount, total)


class Store:
    """Dữ liệu trong bộ nhớ. Một khóa chung cho mọi thao tác đọc và ghi."""

    def __init__(self, seed, today):
        self.today = today
        self.lock = threading.Lock()
        self.products = {p["id"]: dict(p) for p in seed["products"]}
        self.coupons = {c["code"].upper(): dict(c) for c in seed["coupons"]}
        self.orders = {}
        for product in self.products.values():
            product.setdefault("sold", 0)
        seed_has_sold = {p["id"] for p in seed["products"] if "sold" in p}
        for raw in seed.get("orders", []):
            lines = []
            for item in raw["items"]:
                product = self.products[item["product_id"]]
                lines.append(self._line(product, item["quantity"]))
                if raw["status"] != "CANCELLED" and product["id"] not in seed_has_sold:
                    product["sold"] += item["quantity"]
            order = {"recipient": None, "payment_method": None, "created_on": None}
            order.update(raw)
            order["items"] = lines
            self.orders[order["id"]] = order
        self.next_id = max(self.orders, default=0) + 1

    @staticmethod
    def _line(product, quantity):
        return {"product_id": product["id"], "name": product["name"],
                "unit_price": product["price"], "quantity": quantity,
                "line_total": product["price"] * quantity}

    def _price(self, quantities):
        """Tính tiền hàng theo giá của server. Gọi khi đang giữ khóa."""
        lines = []
        for product_id, quantity in quantities.items():
            product = self.products.get(product_id)
            if product is None:
                raise ApiError(422, "PRODUCT_NOT_FOUND", "Sản phẩm không tồn tại.",
                               product_id=product_id)
            lines.append(self._line(product, quantity))
        return lines, sum(line["line_total"] for line in lines)

    def _apply_coupon(self, code, subtotal):
        """Trả về (mã, số tiền giảm). Gọi khi đang giữ khóa."""
        coupon = self.coupons.get(code.strip().upper())
        if coupon is None or not coupon.get("active", True):
            raise ApiError(422, "CODE_NOT_FOUND", "Mã giảm giá không tồn tại.")
        CouponService.check_expiry(coupon, self.today)
        if coupon["used"] >= coupon["max_uses"]:
            raise ApiError(409, "EXHAUSTED", "Mã giảm giá đã hết lượt.")
        return coupon, CouponService.discount(coupon, subtotal, self.today)

    def check(self, code, quantities):
        with self.lock:
            _, subtotal = self._price(quantities)
            coupon, amount = self._apply_coupon(code, subtotal)
            return {"coupon_code": coupon["code"], "subtotal": subtotal,
                    "discount": amount, "total": subtotal - amount}

    def place(self, user, quantities, code, recipient, payment_method):
        # Kiểm tra hết rồi mới ghi, tất cả trong cùng một lần giữ khóa.
        with self.lock:
            lines, subtotal = self._price(quantities)
            for product_id, quantity in quantities.items():
                available = self.products[product_id]["stock"]
                if quantity > available:
                    raise ApiError(409, "OUT_OF_STOCK", "Không đủ tồn kho.",
                                   product_id=product_id, available=available)
            coupon, amount = None, 0
            if code is not None:
                coupon, amount = self._apply_coupon(code, subtotal)

            for product_id, quantity in quantities.items():
                self.products[product_id]["stock"] -= quantity
                self.products[product_id]["sold"] += quantity
            if coupon is not None:
                coupon["used"] += 1
            order = {"id": self.next_id, "user": user, "status": "PENDING",
                     "items": lines, "subtotal": subtotal, "discount": amount,
                     "total": subtotal - amount,
                     "coupon_code": coupon["code"] if coupon else None,
                     "recipient": recipient, "payment_method": payment_method,
                     "created_on": self.today.isoformat()}
            self.orders[order["id"]] = order
            self.next_id += 1
            return dict(order)

    def _owned(self, user, order_id):
        """Đơn của người khác được trả lời giống đơn không tồn tại."""
        order = self.orders.get(order_id)
        if order is None or order["user"] != user:
            raise ApiError(404, "ORDER_NOT_FOUND", "Không tìm thấy đơn hàng.")
        return order

    def get(self, user, order_id):
        with self.lock:
            return dict(self._owned(user, order_id))

    def cancel(self, user, order_id):
        # Kiểm tra trạng thái và hoàn lại trong cùng một lần giữ khóa: chỉ hoàn một lần.
        with self.lock:
            order = self._owned(user, order_id)
            if order["status"] != "PENDING":
                raise ApiError(409, "NOT_PENDING", "Chỉ hủy được đơn đang chờ xử lý.",
                               status=order["status"])
            for line in order["items"]:
                product = self.products[line["product_id"]]
                product["stock"] += line["quantity"]
                product["sold"] = max(0, product["sold"] - line["quantity"])
            if order["coupon_code"] is not None:
                coupon = self.coupons.get(order["coupon_code"].upper())
                if coupon is not None:
                    coupon["used"] = max(0, coupon["used"] - 1)
            order["status"] = "CANCELLED"
            return dict(order)


def parse_order_id(text):
    """Id không phải số thì trả None, để được trả lời như đơn không tồn tại."""
    return int(text) if re.fullmatch(r"[0-9]{1,18}", text) else None


def parse_items(value):
    """Trả về {product_id: quantity}; dòng trùng sản phẩm được cộng dồn."""
    if not isinstance(value, list) or not value:
        raise invalid("items phải là danh sách không rỗng.")
    quantities = {}
    for item in value:
        if not isinstance(item, dict):
            raise invalid("Mỗi phần tử của items phải là object.")
        product_id, quantity = item.get("product_id"), item.get("quantity")
        # type() thay vì isinstance() để loại true/false.
        if type(product_id) is not int or type(quantity) is not int or quantity < 1:
            raise invalid("product_id phải là số nguyên, quantity là số nguyên từ 1.")
        quantities[product_id] = quantities.get(product_id, 0) + quantity
    return quantities


def parse_recipient(value):
    if value is None:
        return None
    fields = ("name", "phone", "address")
    if not isinstance(value, dict) or not all(
            isinstance(value.get(f), str) and value[f].strip() for f in fields):
        raise invalid("recipient phải có name, phone, address là chuỗi không rỗng.")
    return {f: value[f].strip() for f in fields}


class Handler(BaseHTTPRequestHandler):
    timeout = 30
    routes = (
        (re.compile(r"/coupons/check"), "POST", "check_coupon"),
        (re.compile(r"/orders"), "POST", "place_order"),
        (re.compile(r"/orders/([^/]+)"), "GET", "get_order"),
        (re.compile(r"/orders/([^/]+)/cancel"), "POST", "cancel_order"),
    )

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def dispatch(self, method):
        try:
            raw = self.read_body()
            path = self.path.split("?", 1)[0]
            for pattern, allowed, name in self.routes:
                match = pattern.fullmatch(path)
                if match:
                    if method != allowed:
                        raise ApiError(405, "METHOD_NOT_ALLOWED", "Method không được hỗ trợ.")
                    user = (self.headers.get("X-User") or "").strip()
                    if not user:
                        raise ApiError(401, "UNAUTHENTICATED", "Thiếu header X-User.")
                    status, body = getattr(self, name)(user, raw, *match.groups())
                    break
            else:
                raise ApiError(404, "NOT_FOUND", "Đường dẫn không tồn tại.")
        except ApiError as error:
            status, body = error.http, error.body
        except Exception:
            traceback.print_exc()
            status = 500
            body = {"error": {"code": "INTERNAL", "message": "Lỗi máy chủ."}}
        self.reply(status, body)

    def read_body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise invalid("Content-Length không hợp lệ.")
        if length < 0:
            raise invalid("Content-Length không hợp lệ.")
        if length > MAX_BODY:
            raise ApiError(413, "PAYLOAD_TOO_LARGE", "Body quá lớn.")
        return self.rfile.read(length)

    @staticmethod
    def parse_body(raw):
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError):
            raise invalid("Body phải là JSON.")
        if not isinstance(body, dict):
            raise invalid("Body phải là một JSON object.")
        return body

    def check_coupon(self, user, raw):
        body = self.parse_body(raw)
        code = body.get("coupon_code")
        if not isinstance(code, str):
            raise invalid("coupon_code phải là chuỗi.")
        return 200, self.server.store.check(code, parse_items(body.get("items")))

    def place_order(self, user, raw):
        body = self.parse_body(raw)
        quantities = parse_items(body.get("items"))
        code = body.get("coupon_code")
        if code is not None and not isinstance(code, str):
            raise invalid("coupon_code phải là chuỗi hoặc null.")
        recipient = parse_recipient(body.get("recipient"))
        payment_method = body.get("payment_method", "COD")
        if payment_method not in PAYMENT_METHODS:
            raise invalid("payment_method phải là COD hoặc BANK_TRANSFER.")
        return 201, self.server.store.place(user, quantities, code, recipient, payment_method)

    def get_order(self, user, raw, order_id):
        return 200, self.server.store.get(user, parse_order_id(order_id))

    def cancel_order(self, user, raw, order_id):
        return 200, self.server.store.cancel(user, parse_order_id(order_id))

    def reply(self, status, body):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8", "replace")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def send_error(self, code, message=None, explain=None):
        # Lỗi do http.server tự phát sinh (ví dụ method lạ) cũng trả JSON.
        name = "METHOD_NOT_ALLOWED" if code == 501 else "INVALID_REQUEST"
        status = 405 if code == 501 else code
        self.reply(status, {"error": {"code": name, "message": "Request không được hỗ trợ."}})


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

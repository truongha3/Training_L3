"""Lớp chuyển: gọi HTTP và đổi tên trường. Không tính hay sửa kết quả của server."""
import json
import urllib.error
import urllib.request

ROUTES = {
    "check": "POST /coupons/check",
    "place": "POST /orders",
    "get": "GET /orders/{id}",
    "cancel": "POST /orders/{id}/cancel",
}

REASONS = {
    "CODE_NOT_FOUND", "EXPIRED", "EXHAUSTED", "MIN_ORDER", "OUT_OF_STOCK",
    "NOT_PENDING", "ORDER_NOT_FOUND", "FORBIDDEN", "OTHER",
}

# Không đi qua proxy của môi trường khi gọi server cục bộ.
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _call(base, route, user, payload=None, order_id=None):
    method, path = ROUTES[route].split(" ", 1)
    if order_id is not None:
        path = path.replace("{id}", str(order_id))
    headers = {"X-User": user}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(base.rstrip("/") + path, data=data,
                                     headers=headers, method=method)
    try:
        with _opener.open(request, timeout=30) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    try:
        body = json.loads(raw.decode("utf-8"))
    except ValueError:
        body = None
    ok = 200 <= status < 300
    reason = None
    if not ok:
        error = body.get("error") if isinstance(body, dict) else None
        code = error.get("code") if isinstance(error, dict) else None
        reason = code if code in REASONS else "OTHER"
    return {"http": status, "ok": ok, "reason": reason, "body": body}


def check(base, user, code, items):
    result = _call(base, "check", user, {"coupon_code": code, "items": items})
    if result["ok"]:
        result["discount"] = result["body"]["discount"]
    return result


def place(base, user, items, code=None):
    payload = {"items": items}
    if code is not None:
        payload["coupon_code"] = code
    result = _call(base, "place", user, payload)
    if result["ok"]:
        body = result["body"]
        result.update(order_id=body["id"], discount=body["discount"], total=body["total"])
    return result


def get(base, user, order_id):
    result = _call(base, "get", user, order_id=order_id)
    if result["ok"]:
        body = result["body"]
        result.update({key: body[key] for key in ("status", "coupon_code", "discount", "total")})
    return result


def cancel(base, user, order_id):
    return _call(base, "cancel", user, order_id=order_id)

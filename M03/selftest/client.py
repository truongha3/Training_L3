import json
import urllib.error
import urllib.request

ROUTES = {"check": "POST /check", "place": "POST /orders", "get": "GET /orders/{id}", "cancel": "POST /orders/{id}/cancel"}


def call(method, url, user, body=None):
    req = urllib.request.Request(url, method=method, headers={"X-User": user},
                                 data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            http, out = r.status, json.load(r)
    except urllib.error.HTTPError as e:
        http, out = e.code, json.load(e)
    return dict({k: out[k] for k in ("discount", "total", "status", "coupon_code") if k in out},
                http=http, ok=http < 400, reason=out.get("error"), body=out, order_id=out.get("id"))


def check(base, user, code, items):
    return call("POST", base + "/check", user, {"code": code, "items": items})


def place(base, user, items, code=None):
    return call("POST", base + "/orders", user, {"items": items, "code": code})


def get(base, user, order_id):
    return call("GET", f"{base}/orders/{order_id}", user)


def cancel(base, user, order_id):
    return call("POST", f"{base}/orders/{order_id}/cancel", user)

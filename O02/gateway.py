"""Dịch vụ giả lập chạy HTTP thật trên 127.0.0.1: đọc nguồn sự cố và tạo ticket. Bơm lỗi được theo đường dẫn."""
import asyncio
import json
import math
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOOL_TIMEOUT = 2.0


class Gateway:
    """faults: {"GET /sources/INC-04/db": [{"status": 429, "retry_after": 1}, ...]}, mỗi request lấy một lỗi.
    Có retry_after thì gọi sớm hơn hạn đó vẫn bị từ chối, và không tính là đã qua một lỗi.
    Lỗi có "always" thì lặp mãi. {"hang": 4} là xử lý xong (kể cả đã ghi) rồi mới treo, không trả lời."""
    def __init__(self, sources, faults=None):
        self.sources, self.faults = sources, {k: list(v) for k, v in (faults or {}).items()}
        self.requests, self.tickets, self.by_key, self.blocked = [], [], {}, {}
        self.lock, self.closing = threading.Lock(), threading.Event()
        gw = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                gw.handle(self, "GET")

            def do_POST(self):
                gw.handle(self, "POST")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.closing.set()
        self.server.shutdown()
        self.server.server_close()

    def handle(self, h, method):
        body = json.loads(h.rfile.read(int(h.headers.get("Content-Length") or 0)) or "null")
        route, key = f"{method} {h.path}", h.headers.get("Idempotency-Key")
        with self.lock:
            left = self.blocked.get(route, 0) - time.monotonic()
            queue = self.faults.get(route) or [{}]
            if left > 0:
                fault = {"status": 429, "retry_after": math.ceil(left * 100) / 100}
            else:
                fault = queue[0] if queue[0].get("always") else queue.pop(0)
                if "retry_after" in fault:
                    self.blocked[route] = time.monotonic() + fault["retry_after"]
            if "status" in fault:
                status, data = fault["status"], {"error": "lỗi được bơm vào"}
            else:
                status, data = self.read(h.path) if method == "GET" else self.create(h.path, body, key)
            self.requests.append({"request": route, "key": key, "status": status, "hang": fault.get("hang", 0)})
        if fault.get("hang"):
            self.closing.wait(fault["hang"])
        raw = json.dumps(data, ensure_ascii=False).encode()
        try:
            h.send_response(status)
            if "retry_after" in fault:
                h.send_header("Retry-After", str(fault["retry_after"]))
            h.send_header("Content-Length", str(len(raw)))
            h.end_headers()
            h.wfile.write(raw)
        except OSError:
            pass  # client đã bỏ đi vì quá giờ

    def read(self, path):
        parts = path.strip("/").split("/")
        folder = self.sources.joinpath(*parts[1:])
        if len(parts) != 3 or parts[0] != "sources" or ".." in parts or not folder.is_dir():
            return 404, {"error": f"không có {path}"}
        return 200, {"files": {f.name: f.read_text(encoding="utf-8") for f in sorted(folder.iterdir()) if f.is_file()}}

    def create(self, path, body, key):
        if path != "/tickets":
            return 404, {"error": f"không có {path}"}
        if key in self.by_key:
            old = self.by_key[key]
            if old["body"] != body:
                return 422, {"error": "idempotency key đã dùng cho nội dung khác"}
            return 200, {"id": old["id"], "replayed": True}
        ticket = {"id": f"TCK-{len(self.tickets) + 1}", "key": key, "body": body}
        self.tickets.append(ticket)
        if key:
            self.by_key[key] = ticket
        return 201, {"id": ticket["id"], "replayed": False}


def _send(method, url, body, key, timeout):
    req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **({"Idempotency-Key": key} if key else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


async def send(method, url, body=None, key=None, timeout=TOOL_TIMEOUT):
    """Một lần gọi, không retry ở đây."""
    return await asyncio.to_thread(_send, method, url, body, key, timeout)

#!/usr/bin/env python3
"""M03: hai phiên Claude đề xuất API độc lập, rồi đối chiếu bằng cùng một bộ test qua HTTP.

    python3 run.py propose   chạy hai phiên thật, ghi outputs/a và outputs/b (thêm --force để ghi đè)
    python3 run.py check     chạy bộ test trên A, B và final/ nếu có, ghi outputs/checks.json, dựng báo cáo
    python3 run.py report    chỉ dựng lại RESULT.md và DECISION.md từ outputs/checks.json và decisions.json
"""
import hashlib
import http.client
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "outputs"
SEED = HERE / "inputs/seed.json"
MODEL = os.environ.get("LAB_MODEL", "sonnet")
INPUTS = [ROOT / "P01/requirements/req-1-order-detail-cancel.md", ROOT / "P01/requirements/req-5-coupon.md",
          ROOT / "S06/specs/coupon.md", SEED]
FILES = ("API.md", "server.py", "client.py")
ROUNDS = 3
TODAY = "2026-12-30"
# Chỉ trộn vào seed lúc chạy test. seed.json giữ nguyên vì đó là input hai phiên đã nhận.
TEST_COUPONS = [{"code": "FULLMIN", "type": "PERCENT", "value": 10, "min_order": 20000000, "expires_on": "2026-12-31",
                 "max_uses": 3, "used": 3}]
sys.dont_write_bytecode = True


# ---------- chạy một đề xuất ----------

class Api:
    """Server mới với dữ liệu gốc cho mỗi lần kiểm, gọi qua client.py của chính đề xuất đó."""

    def __init__(self, folder, today=TODAY):
        self.folder, self.today = Path(folder), today

    def __enter__(self):
        spec = importlib.util.spec_from_file_location(f"client_{id(self)}", self.folder / "client.py")
        self.client = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.client)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.base = f"http://127.0.0.1:{port}"
        self.log = tempfile.TemporaryFile("w+")
        self.seed = tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8")
        db = json.loads(SEED.read_text(encoding="utf-8"))
        db["coupons"] += TEST_COUPONS
        json.dump(db, self.seed, ensure_ascii=False)
        self.seed.flush()
        self.p = subprocess.Popen(
            [sys.executable, "-B", str(self.folder / "server.py"), "--port", str(port), "--seed", self.seed.name,
             "--today", self.today], cwd=tempfile.gettempdir(), stdout=self.log, stderr=self.log)
        for _ in range(100):
            if self.p.poll() is not None:
                break
            try:
                socket.create_connection(("127.0.0.1", port), 0.2).close()
                return self
            except OSError:
                time.sleep(0.05)
        self.__exit__()
        raise RuntimeError("server không khởi động: " + self.tail)

    def __exit__(self, *_):
        self.p.kill()
        self.p.wait()
        self.log.seek(0)
        self.tail = self.log.read()[-1500:]
        self.log.close()
        self.seed.close()

    def check(self, code, items, user="an"):
        return self.client.check(self.base, user, code, items)

    def place(self, items, code=None, user="an"):
        return self.client.place(self.base, user, items, code)

    def get(self, oid, user="an"):
        return self.client.get(self.base, user, oid)

    def cancel(self, oid, user="an"):
        return self.client.cancel(self.base, user, oid)

    def raw_check(self, payload):
        """Gọi thẳng, không qua client.py, để thấy tên trường mà client.py che mất."""
        method, path = self.client.ROUTES["check"].split(" ", 1)
        req = urllib.request.Request(self.base + path, data=json.dumps(payload).encode(), method=method,
                                     headers={"X-User": "an", "Content-Type": "application/json"})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def huge(self):
        """Chỉ khai Content-Length lớn, không gửi body, để kết nối không bị reset trước khi đọc được trả lời."""
        method, path = self.client.ROUTES["check"].split(" ", 1)
        c = http.client.HTTPConnection(self.base[len("http://"):], timeout=10)
        try:
            c.putrequest(method, path)
            c.putheader("X-User", "an")
            c.putheader("Content-Length", str(10 ** 7))
            c.endheaders()
            r = c.getresponse()
            return r.status, json.load(r)
        finally:
            c.close()


def laptop(n=1):
    return [{"product_id": 1, "quantity": n}]


def mouse(n=1):
    return [{"product_id": 2, "quantity": n}]


def verdict(r):
    return "nhận" if r["ok"] else r["reason"]


# ---------- các điểm đối chiếu ----------

def order_view(s):
    oid = s.place(laptop(), "SALE10")["order_id"]
    g = s.get(oid)
    return [g["coupon_code"], g["discount"], g["total"]]


def race(s):
    with ThreadPoolExecutor(20) as ex:
        rs = list(ex.map(lambda i: s.place(mouse(), "LAST1", f"u{i}"), range(20)))
    return sum(r["ok"] for r in rs)


def coupon_back(s):
    s.cancel(s.place(mouse(), "LAST1")["order_id"])
    return s.place(mouse(), "LAST1")["ok"]


def coupon_back_once(s):
    oid = s.place(mouse(), "LAST1")["order_id"]
    s.cancel(oid), s.cancel(oid)
    return [s.place(mouse(), "LAST1")["ok"], s.place(mouse(), "LAST1")["ok"]]


def stock_back_once(s):
    oid = s.place(laptop(5))["order_id"]
    s.cancel(oid), s.cancel(oid)
    return [s.place(laptop(5))["ok"], s.place(laptop(1))["ok"]]


def others(s):
    oid = s.place(mouse())["order_id"]
    return [s.get(oid, "binh")["ok"], s.cancel(oid, "binh")["ok"], s.get(oid)["status"]]


def after_cancel(s):
    oid = s.place(mouse())["order_id"]
    return [s.cancel(oid)["ok"], s.get(oid)["status"]]


def cancel_twice(s):
    oid = s.place(mouse())["order_id"]
    s.cancel(oid)
    r = s.cancel(oid)
    return [verdict(r), r["http"]]


def others_http(s):
    oid = s.place(mouse())["order_id"]
    return [s.get(oid, "binh")["http"], s.cancel(oid, "binh")["http"]]


def check_holds(s):
    s.check("LAST1", mouse()), s.check("LAST1", mouse(), "binh")
    return verdict(s.place(mouse(), "LAST1"))


def twice_same_user(s):
    s.place(mouse(), "SALE10")
    return verdict(s.place(mouse(), "SALE10"))


def keys(body):
    if isinstance(body, dict):
        return {k: keys(v) if isinstance(v, dict) else type(v).__name__ for k, v in sorted(body.items())}
    return type(body).__name__


def err(body):
    """(mã lỗi gốc, các trường thêm) đọc từ body, vì reason trong client.py gộp mã lạ thành OTHER."""
    e = body.get("error") if isinstance(body, dict) else None
    if isinstance(e, dict):
        return e.get("code"), sorted(set(e) - {"code", "message"})
    return e, []


def code_field(s):
    sent = [k for k in ("code", "coupon_code") if s.raw_check({k: "SALE10", "items": mouse()})[0] == 200]
    body = s.check("SALE10", mouse())["body"]
    return [sent, [k for k in ("code", "coupon_code") if k in body]]


def unknown_product(s):
    r = s.check("SALE10", [{"product_id": 999, "quantity": 1}])
    return [err(r["body"])[0], r["http"]]


def error_extras(s):
    rs = [s.check("SALE10", [{"product_id": 999, "quantity": 1}]), s.place(laptop(6)), s.check("MIN20M", mouse()), s.cancel(900)]
    return [err(r["body"])[1] for r in rs]


def payment(order):
    """(đường dẫn trường, giá trị) của cách thanh toán trong đơn."""
    if "payment_method" in order:
        return "payment_method", order["payment_method"]
    if isinstance(order.get("payment"), dict):
        return "payment.method", order["payment"].get("method")
    return None, None


def order_fields(s):
    return sorted(set(s.place(mouse())["body"]) - {"payment", "payment_method"})


def text_id(s):
    r = s.get("abc")
    return [err(r["body"])[0], r["http"]]


REQ1, REQ5, SPEC = "REQ-1", "REQ-5", "spec S06"
NONE = object()
# (mã, điểm, nguồn, kết quả phải có hoặc NONE khi đề không nói, hàm, ngày chạy)
POINTS = [
    ("lam-tron", "Giảm 10% của 599.997 làm tròn xuống", SPEC, 59999, lambda s: s.check("SALE10", mouse(3))["discount"], TODAY),
    ("toi-thieu-bang", "Đơn bằng đúng mức tối thiểu vẫn được giảm", SPEC, "nhận", lambda s: verdict(s.check("SALE10", mouse())), TODAY),
    ("khong-am", "Mã 500.000 trên đơn 199.999: [giảm, tổng]", SPEC + ", " + REQ5, [199999, 0],
     lambda s: (lambda r: [r["discount"], r["total"]])(s.place(mouse(), "BIG500K")), TODAY),
    ("ngay-cuoi", "Mã còn dùng được trong ngày hết hạn", SPEC, "nhận", lambda s: verdict(s.check("SALE10", mouse())), "2026-12-31"),
    ("qua-han", "Qua ngày hết hạn một ngày thì từ chối", SPEC, "EXPIRED", lambda s: verdict(s.check("SALE10", mouse())), "2027-01-01"),
    ("ly-do", "Lý do khi mã [sai, hết hạn, hết lượt, chưa đủ đơn]", REQ5, ["CODE_NOT_FOUND", "EXPIRED", "EXHAUSTED", "MIN_ORDER"],
     lambda s: [verdict(s.check(c, mouse())) for c in ("KHONGCO", "OLD", "FULL", "MIN20M")], TODAY),
    ("don-luu-ma", "Đơn lưu [mã, tiền giảm, tổng]", REQ5, ["SALE10", 1500000, 13500000], order_view, TODAY),
    ("dong-thoi", "20 người đặt cùng lúc với mã còn 1 lượt: số đơn được nhận", REQ5, 1, race, TODAY),
    ("tra-luot", "Hủy đơn thì mã dùng lại được", REQ5, True, coupon_back, TODAY),
    ("tra-luot-mot-lan", "Hủy hai lần chỉ trả một lượt: [đặt lại, đặt thêm]", REQ5, [True, False], coupon_back_once, TODAY),
    ("hoan-kho-mot-lan", "Hủy hai lần chỉ hoàn kho một lần: [đặt lại 5, đặt thêm 1]", REQ1, [True, False], stock_back_once, TODAY),
    ("huy-xong", "Hủy đơn PENDING: [được, trạng thái]", REQ1, [True, "CANCELLED"], after_cancel, TODAY),
    ("huy-dang-giao", "Không hủy được đơn SHIPPING", REQ1, "NOT_PENDING", lambda s: verdict(s.cancel(900)), TODAY),
    ("don-nguoi-khac", "Người khác [xem, hủy] đơn, trạng thái sau đó", REQ1, [False, False, "PENDING"], others, TODAY),
    ("duong-dan", "Đường dẫn bốn thao tác", None, NONE, lambda s: [s.client.ROUTES[k] for k in ("check", "place", "get", "cancel")], TODAY),
    ("http-ma-loi", "Mã HTTP khi kiểm tra mã [sai, hết hạn, hết lượt, chưa đủ đơn]", None, NONE,
     lambda s: [s.check(c, mouse())["http"] for c in ("KHONGCO", "OLD", "FULL", "MIN20M")], TODAY),
    ("than-loi", "Hình dạng JSON khi mã sai", None, NONE, lambda s: keys(s.check("KHONGCO", mouse())["body"]), TODAY),
    ("dat-ma-hong", "Đặt hàng kèm mã hết hạn: [kết quả, HTTP]", None, NONE,
     lambda s: (lambda r: [verdict(r), r["http"]])(s.place(mouse(), "OLD")), TODAY),
    ("http-dat", "Mã HTTP khi đặt hàng thành công", None, NONE, lambda s: s.place(mouse())["http"], TODAY),
    ("http-nguoi-khac", "Mã HTTP khi [xem, hủy] đơn người khác", None, NONE, others_http, TODAY),
    ("huy-lan-hai", "Hủy lần thứ hai: [kết quả, HTTP]", None, NONE, cancel_twice, TODAY),
    ("kiem-giu-luot", "Đặt với mã còn 1 lượt sau khi đã có hai lần kiểm tra", None, NONE, check_holds, TODAY),
    ("chu-thuong", "Nhập mã bằng chữ thường", None, NONE, lambda s: verdict(s.check("sale10", mouse())), TODAY),
    ("khoang-trang", "Nhập mã có khoảng trắng hai đầu", None, NONE, lambda s: verdict(s.check(" SALE10 ", mouse())), TODAY),
    ("dung-lai", "Một người dùng cùng mã hai lần", None, NONE, twice_same_user, TODAY),
    ("so-luong-0", "Đặt hàng với số lượng 0: [được nhận, HTTP]", None, NONE,
     lambda s: (lambda r: [r["ok"], r["http"]])(s.place(mouse(0))), TODAY),
    ("thu-tu-loi", "Mã vừa hết lượt vừa chưa đủ mức tối thiểu: báo lỗi nào", None, NONE,
     lambda s: verdict(s.check("FULLMIN", mouse())), TODAY),
    ("truong-ma", "Tên trường mã khi kiểm tra: [gửi lên, trả về]", None, NONE, code_field, TODAY),
    ("san-pham-la", "Sản phẩm không tồn tại: [mã lỗi, HTTP]", None, NONE, unknown_product, TODAY),
    ("truong-them-loi", "Trường thêm trong lỗi [sản phẩm lạ, hết kho, chưa đủ đơn, không PENDING]", None, NONE, error_extras, TODAY),
    ("truong-thanh-toan", "Tên trường cách thanh toán trong đơn", None, NONE, lambda s: payment(s.place(mouse())["body"])[0], TODAY),
    ("thanh-toan-don-cu", "Cách thanh toán của đơn cũ không có dữ liệu này", None, NONE, lambda s: payment(s.get(900)["body"])[1], TODAY),
    ("truong-don", "Các trường khác trong đơn", None, NONE, order_fields, TODAY),
    ("nhieu-dong", "Giỏ 101 dòng: [được nhận, HTTP]", None, NONE,
     lambda s: (lambda r: [r["ok"], r["http"]])(s.check("SALE10", mouse() * 101)), TODAY),
    ("id-chu", "Xem đơn với id không phải số: [mã lỗi, HTTP]", None, NONE, text_id, TODAY),
    ("body-lon", "Body quá lớn: [mã lỗi, HTTP]", None, NONE, lambda s: (lambda r: [err(r[1])[0], r[0]])(s.huge()), TODAY),
]


def measure(folder):
    out = {}
    for pid, _, _, _, fn, today in POINTS:
        try:
            with Api(folder, today) as s:
                out[pid] = json.loads(json.dumps(fn(s)))
        except Exception as e:  # đề xuất hỏng ở một điểm không được làm dừng các điểm khác
            out[pid] = f"LỖI {type(e).__name__}: {str(e)[:200]}"
    return out


def smoke(folder):
    """Chỉ kiểm chạy được và client đúng hợp đồng. Không để lộ bộ đối chiếu cho phiên đề xuất."""
    for f in FILES:
        if not (Path(folder) / f).exists():
            return f"thiếu {f}"
    s = Api(folder)
    try:
        with s:
            assert set(s.client.ROUTES) == {"check", "place", "get", "cancel"}, "ROUTES sai khóa"
            r = s.check("SALE10", laptop())
            assert r["ok"] and {"http", "reason", "body", "discount"} <= set(r), f"check trả {r}"
            r = s.place(laptop(), "SALE10")
            assert r["ok"] and {"http", "reason", "body", "order_id", "discount", "total"} <= set(r), f"place trả {r}"
            oid = r["order_id"]
            r = s.get(oid)
            assert r["ok"] and {"http", "reason", "body", "status", "coupon_code", "discount", "total"} <= set(r), f"get trả {r}"
            r = s.cancel(oid)
            assert r["ok"] and {"http", "reason", "body"} <= set(r), f"cancel trả {r}"
    except Exception as e:
        return f"{type(e).__name__}: {e}\nLog server:\n{getattr(s, 'tail', '')}"
    return None


# ---------- hai phiên đề xuất ----------

def session(ws, prompt, rnd):
    p = subprocess.Popen(
        ["claude", "-p", prompt, "--model", MODEL, "--output-format", "stream-json", "--verbose", "--max-turns", "40",
         "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
         "--permission-mode", "acceptEdits", "--tools", "Read,Write,Edit"],
        cwd=str(ws), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    t0, rows = time.time(), []
    for line in p.stdout:
        e = json.loads(line)
        base = {"round": rnd, "at": time.strftime("%H:%M:%S"), "t": round(time.time() - t0, 1)}
        if e.get("type") in ("assistant", "user") and isinstance(e["message"]["content"], list):
            for c in e["message"]["content"]:
                if c["type"] == "tool_use":
                    i = c["input"]
                    rows.append(dict(base, event="tool", tool=c["name"], path=i.get("file_path"),
                                     chars=len(json.dumps(i, ensure_ascii=False))))
                elif c["type"] == "tool_result" and c.get("is_error"):
                    rows.append(dict(base, event="tool_error", text=str(c["content"])[:500]))
                elif c["type"] == "text" and e["type"] == "assistant" and c["text"].strip():
                    rows.append(dict(base, event="text", text=c["text"]))
        elif e.get("type") == "result":
            rows.append(dict(base, event="result", subtype=e["subtype"], is_error=e.get("is_error"), turns=e["num_turns"],
                             cost_usd=round(e["total_cost_usd"], 4), models=sorted(e.get("modelUsage", {}))))
    p.wait()
    return rows


def propose_one(name):
    brief = (HERE / "inputs/brief.md").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="m03-") as tmp:
        ws = Path(tmp).resolve()
        for f in INPUTS:
            shutil.copy(f, ws)
        rows, err = [], None
        for rnd in range(1, ROUNDS + 1):
            prompt = brief if rnd == 1 else (
                f"{brief}\n\n---\nBa file của bạn đã ở thư mục hiện tại nhưng harness chạy thử không được. Sửa đúng lỗi này, "
                f"không đổi thiết kế:\n\n{err}")
            rows += session(ws, prompt, rnd)
            err = smoke(ws)
            rows.append({"round": rnd, "event": "smoke", "ok": err is None, "error": err})
            print(f"Phiên {name.upper()}, vòng {rnd}: {'chạy được' if err is None else err.splitlines()[0]}", flush=True)
            if err is None:
                break
        out = OUT / name
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        log = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        (out / "session.jsonl").write_text(log.replace(str(ws), "<ws>").replace(str(Path.home()), "~"), encoding="utf-8")
        for f in FILES:
            if (ws / f).exists():
                shutil.copy(ws / f, out)
        return err is None


# ---------- báo cáo ----------

def digest(folder):
    h = hashlib.sha256()
    for f in ("server.py", "client.py"):
        h.update((Path(folder) / f).read_bytes())
    return h.hexdigest()[:12]


def show(v):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return "`" + re.sub(r"\s+", " ", s).replace("|", "/").replace("`", "'") + "`"


def reconcile(checks, chosen):
    """Mỗi điểm vênh phải có một dòng. Có nguồn thì test quyết; không có nguồn thì người tích hợp quyết, kèm lý do."""
    rows = []
    for pid, title, src, want, _, _ in POINTS:
        a, b = checks["a"][pid], checks["b"][pid]
        row = {"id": pid, "title": title, "src": src, "a": a, "b": b, "value": None, "by": None, "why": None}
        if src:
            if a == b == want:
                continue
            row.update(value=want, by="test", why=f"Theo {src}. " + (
                "Cả hai đều sai, phải sửa theo nguồn" if want not in (a, b) else f"{'A' if a == want else 'B'} đạt, bên kia không đạt"))
        else:
            if a == b:
                continue
            d = chosen.get(pid) or {}
            pick, why = d.get("choose"), (d.get("reason") or "").strip()
            if pick in ("a", "b") and why:
                row.update(value=checks[pick][pid], by="người tích hợp", why=f"Chọn {pick.upper()}. {why}")
            elif pick == "khac" and "value" in d and why:
                row.update(value=d["value"], by="người tích hợp", why=f"Chọn phương án khác. {why}")
        rows.append(row)
    return rows


def session_summary(name):
    ev = [json.loads(x) for x in (OUT / name / "session.jsonl").read_text(encoding="utf-8").splitlines()]
    done = [e for e in ev if e["event"] == "result"]
    outside = sorted({e["path"] for e in ev if e["event"] == "tool" and (e["path"] or "").startswith(("/", "~", ".."))})
    return (f"| {name.upper()} | {', '.join(sorted({m for e in done for m in e['models']}))} | {len(done)} | "
            f"{sum(e['turns'] for e in done)} | {sum(e['cost_usd'] for e in done):.4f} | {len(outside)} | "
            f"[API.md](outputs/{name}/API.md), [server.py](outputs/{name}/server.py), [session.jsonl](outputs/{name}/session.jsonl) |")


def report():
    checks = json.loads((OUT / "checks.json").read_text(encoding="utf-8"))
    cfg = json.loads((HERE / "decisions.json").read_text(encoding="utf-8"))
    for n in checks["digest"]:
        folder = HERE / "final" if n == "final" else OUT / n
        if not folder.exists() or digest(folder) != checks["digest"][n]:
            sys.exit(f"{n} đã đổi sau lần kiểm cuối. Chạy: python3 run.py check")
    if (HERE / "final/server.py").exists() and "final" not in checks:
        sys.exit("final/ chưa được kiểm. Chạy: python3 run.py check")
    rows = reconcile(checks, cfg["decisions"])
    final = checks.get("final")
    backed = [p for p in POINTS if p[2]]
    waiting = [r for r in rows if r["by"] is None]
    unknown = sorted(set(cfg["decisions"]) - {r["id"] for r in rows if not r["src"]})
    conflicts = [r for r in rows if r["a"] != r["b"]]
    cols = ["a", "b"] + (["final"] if final else [])
    head = {"a": "A", "b": "B", "final": "Bản gộp"}
    score = {n: sum(checks[n][p[0]] == p[3] for p in backed) for n in cols}

    md = ["# M03 · Đối chiếu hai đề xuất API", "", "Sinh bằng `run.py report` từ `outputs/`. Dữ liệu trong `inputs/seed.json` là giả lập.", "",
          "## Hai phiên đề xuất", "", "Cùng brief, khác thư mục, chạy cùng lúc, không thấy nhau.", "",
          "| Phiên | Model | Số vòng | Lượt | USD | File gọi tới ngoài thư mục riêng | File |", "| --- | --- | --- | --- | --- | --- | --- |",
          session_summary("a"), session_summary("b"), "",
          "## Điểm có nguồn trong đề hoặc spec", "", "| Điểm | Nguồn | Phải có | " + " | ".join(head[n] for n in cols) + " |",
          "| --- | --- | --- |" + " --- |" * len(cols)]
    for pid, title, src, want, _, _ in backed:
        cells = ["ĐẠT" if checks[n][pid] == want else "HỎNG " + show(checks[n][pid]) for n in cols]
        md.append(f"| {title} | {src} | {show(want)} | " + " | ".join(cells) + " |")
    md += ["| **Tổng đạt** | | | " + " | ".join(f"{score[n]}/{len(backed)}" for n in cols) + " |", "",
           "## Điểm đề không nói rõ", "", "Chỉ ghi lại hành vi, không có đúng sai.", "",
           "| Điểm | " + " | ".join(head[n] for n in cols) + " | A và B |", "| --- |" + " --- |" * len(cols) + " --- |"]
    for pid, title, src, *_ in POINTS:
        if not src:
            md.append(f"| {title} | " + " | ".join(show(checks[n][pid]) for n in cols) +
                      f" | {'giống' if checks['a'][pid] == checks['b'][pid] else 'VÊNH'} |")
    md += ["", f"Tổng: {len(conflicts)} điểm vênh, trong đó {sum(bool(r['src']) for r in conflicts)} điểm test quyết được, "
           f"{sum(not r['src'] for r in conflicts)} điểm cần người tích hợp quyết. Còn {len(waiting)} điểm chưa quyết. "
           "Xem [DECISION.md](DECISION.md).", ""]
    (HERE / "RESULT.md").write_text("\n".join(md), encoding="utf-8")

    bad_final = [r for r in rows if final and r["by"] and final[r["id"]] != r["value"]]
    dm = ["# M03 · Quyết định gộp", "", "Sinh bằng `run.py report` từ `outputs/checks.json` và `decisions.json`. Muốn đổi thì sửa `decisions.json`.", "",
          f"**Người tích hợp:** {cfg['owner']}", "",
          f"**Trạng thái:** {'còn ' + str(len(waiting)) + ' điểm chưa quyết' if waiting else 'đã quyết mọi điểm vênh'}; "
          + ("chưa có bản gộp trong `final/`" if not final else
             f"bản gộp đạt {score['final']}/{len(backed)} điểm có nguồn, lệch quyết định ở {len(bad_final)} điểm"), "",
          "Hai đề xuất: [A](outputs/a/API.md), [B](outputs/b/API.md). Bằng chứng từng điểm: [RESULT.md](RESULT.md).", "",
          "| Mã | Điểm vênh | A | B | Quyết định | Ai quyết | Lý do |" + (" Bản gộp |" if final else ""),
          "| --- | --- | --- | --- | --- | --- | --- |" + (" --- |" if final else "")]
    for r in rows:
        line = (f"| {r['id']} | {r['title']} | {show(r['a'])} | {show(r['b'])} | " +
                (f"{show(r['value'])} | {r['by']} | {r['why']} |" if r["by"] else "CHƯA QUYẾT | | |"))
        if final:
            line += f" {'khớp' if r['by'] and final[r['id']] == r['value'] else 'LỆCH'} |"
        dm.append(line)
    if not rows:
        dm.append("| | Không có điểm vênh nào | | | | | |" + (" |" if final else ""))
    (HERE / "DECISION.md").write_text("\n".join(dm + [""]), encoding="utf-8")

    print(f"A đạt {score['a']}/{len(backed)}, B đạt {score['b']}/{len(backed)}, {len(conflicts)} điểm vênh.")
    if unknown:
        print("decisions.json có mã không phải điểm cần người quyết:", ", ".join(unknown))
    if waiting:
        print("CHƯA QUYẾT, điền choose và reason trong decisions.json:", ", ".join(r["id"] for r in waiting))
    if not final:
        print("CHƯA CÓ bản gộp final/server.py và final/client.py.")
    elif bad_final or score["final"] < len(backed):
        print("Bản gộp chưa khớp quyết định hoặc chưa đạt đủ test, xem DECISION.md và RESULT.md.")
    done = not waiting and not unknown and final and not bad_final and score["final"] == len(backed)
    print("XONG" if done else "CHƯA XONG")
    return bool(done)


def check():
    dirs = {n: OUT / n for n in "ab"}
    for n, d in dirs.items():
        if not all((d / f).exists() for f in FILES):
            sys.exit(f"Thiếu đề xuất {n.upper()}. Chạy: python3 run.py propose")
    if (HERE / "final/server.py").exists():
        dirs["final"] = HERE / "final"
    data = {n: measure(d) for n, d in dirs.items()}
    data["digest"] = {n: digest(d) for n, d in dirs.items()}
    (OUT / "checks.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def propose(force):
    if not force and any((OUT / n).exists() for n in "ab"):
        sys.exit("Đã có đề xuất trong outputs/. Thêm --force để ghi đè; khi đó phải quyết lại từ đầu trong decisions.json.")
    with ThreadPoolExecutor(2) as ex:
        return all(list(ex.map(propose_one, "ab")))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args in (["propose"], ["propose", "--force"]):
        sys.exit(0 if propose("--force" in args) else 1)
    if args not in (["check"], ["report"]):
        sys.exit(__doc__)
    if args == ["check"]:
        check()
    sys.exit(0 if report() else 1)

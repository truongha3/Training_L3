#!/usr/bin/env python3
"""Sinh bộ sự cố log dài (dữ liệu giả lập) vào data_long/. Cùng seed thì ra cùng dữ liệu.

Mỗi sự cố là một ngày của Laptopshop: log 6 service, ảnh chụp database mỗi 15 phút, cấu hình và lịch sử thay đổi.
Các ca đi theo cặp có triệu chứng giống nhau nhưng nguyên nhân khác nhau, và ca nào cũng có manh mối gây nhiễu.
Ca THU chỉ để kiểm hạ tầng và ước chi phí, không tính điểm.
"""
import json
import random
import shutil
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEST = HERE / "data_long"
DAY = datetime(2026, 12, 22)
SERVICES = ["order-service", "payment-service", "inventory-service", "catalog-service", "customer-service", "report-job"]
LINES = 900  # số request mỗi service

CASES = {
    "THU": ("het_dia", "Từ khoảng 15 giờ, nhiều thao tác lưu dữ liệu bị lỗi, xem thì vẫn được."),
    "L01": ("ro_ri_ket_noi", "Chiều nay đặt hàng lỗi 500 từng đợt, càng về sau càng nhiều."),
    "L02": ("pool_qua_nho", "Chiều nay đặt hàng lỗi 500 từng đợt, khách phàn nàn nhiều."),
    "L03": ("giu_lock_lau", "Thỉnh thoảng bấm đặt hàng thì quay cả chục giây mới xong, lúc khác vẫn nhanh."),
    "L04": ("timeout_qua_ngan", "Một số khách báo đã bị trừ tiền nhưng đơn vẫn ghi chờ thanh toán."),
    "L05": ("dich_vu_dich_cham", "Khách báo thanh toán xong mà đơn vẫn ghi chờ thanh toán, sáng thì chưa thấy ai kêu."),
    "L06": ("replica_tre", "Khách sửa địa chỉ xong, mở lại vẫn thấy địa chỉ cũ."),
    "L07": ("cache_giu_ban_cu", "Khách đổi địa chỉ nhận hàng nhưng trang hồ sơ vẫn hiện địa chỉ cũ."),
    "L08": ("lech_mui_gio", "Doanh thu ngày 21/12 trên báo cáo không khớp với số của kế toán."),
}


def ts(sec, ms=0):
    return (DAY + timedelta(seconds=sec)).strftime("%Y-%m-%d %H:%M:%S") + f".{ms:03d}"


def hhmm(h, m=0, s=0):
    return h * 3600 + m * 60 + s


def traffic(rnd):
    """Giờ của một request: đông buổi chiều tối."""
    return int(rnd.choices(range(24), [1, 1, 1, 1, 1, 2, 4, 6, 9, 10, 10, 9, 8, 9, 10, 11, 11, 11, 12, 13, 13, 9, 5, 2])[0] * 3600
               + rnd.random() * 3600)


PATHS = {
    "order-service": [("POST /orders", 201, 95), ("GET /orders/{id}", 200, 28), ("GET /customers/{c}/orders", 200, 41), ("POST /orders/{id}/cancel", 200, 60), ("GET /invoices/{id}/export", 200, 310)],
    "payment-service": [("POST /payments", 200, 4150), ("GET /payments/{id}", 200, 22), ("POST /refunds", 200, 640)],
    "inventory-service": [("POST /reservations", 200, 55), ("GET /stock/{p}", 200, 12), ("POST /stock/import", 200, 420)],
    "catalog-service": [("GET /products/{p}", 200, 15), ("GET /products?page={n}", 200, 70), ("PUT /products/{p}", 200, 44)],
    "customer-service": [("GET /customers/{c}", 200, 14), ("PUT /customers/{c}/address", 200, 33), ("GET /customers/{c}/addresses", 200, 18), ("POST /login", 200, 120)],
    "report-job": [("đọc lô đơn {n}", "ok", 800), ("ghi file tạm {n}", "ok", 90)],
}
NOISE = {
    "order-service": ["WARN  [cart-cleaner] bỏ qua giỏ {n}: đã đặt hàng", "WARN  [http] client đóng kết nối trước khi nhận hết phản hồi /orders/{id}", "ERROR [mail] gửi thư xác nhận đơn {id} thất bại, thử lại lần 1", "INFO  [mail] gửi thư xác nhận đơn {id} thành công ở lần 2"],
    "payment-service": ["WARN  [gc] pause young 212ms", "WARN  [callback] nhận trùng callback giao dịch {n}, bỏ qua", "INFO  [reconcile] khớp {n} giao dịch"],
    "inventory-service": ["WARN  [stock] sản phẩm {p} còn dưới 5", "INFO  [sync] nhận 40 thay đổi từ kho"],
    "catalog-service": ["WARN  [image] ảnh sản phẩm {p} thiếu bản nhỏ", "INFO  [cache] product hit ratio 0.91"],
    "customer-service": ["WARN  [login] sai mật khẩu, customer={c}", "INFO  [session] dọn {n} phiên hết hạn"],
    "report-job": ["INFO  [report] còn {n} lô", "WARN  [report] lô {n} chậm, thử lại"],
}


class Day:
    def __init__(self, cid):
        self.rnd = random.Random(f"o01-long-{cid}")
        self.log = {s: [] for s in SERVICES}
        self.peak = 1.0
        self.sleep = lambda t: self.rnd.randint(6, 12)       # số phiên order_svc đang nghỉ
        self.active = lambda t: self.rnd.randint(1, 4)       # số phiên order_svc đang chạy lệnh
        self.lag = lambda t: self.rnd.choice([0, 0, 0, 1])
        self.disk = lambda t: 61
        self.extra_db = {}                                   # {giây: [dòng]}
        self.pool, self.pay_timeout = 30, 10000
        self.changes, self.cache_profile = [], None
        self.pay_month = [("2026-10", 4.2, 5.1), ("2026-11", 4.1, 5.0), ("2026-12 (1-21)", 4.2, 5.1)]
        self.report_zone, self.db_files = "Asia/Ho_Chi_Minh", {}
        r = self.rnd
        for s in SERVICES:
            for _ in range(LINES):
                t = traffic(r)
                path, code, base = r.choices(PATHS[s], [6, 5, 4, 1, 1][:len(PATHS[s])])[0]
                self.add(s, t, f"INFO  [req-{r.randint(10000, 99999)}] {self.fill(path)} {code} {int(base * r.uniform(.8, 1.35))}ms")
            for _ in range(70):
                self.add(s, traffic(r), self.fill(r.choice(NOISE[s])))

    def fill(self, text):
        r = self.rnd
        return text.format(id=r.randint(93000, 95999), c=r.randint(100, 999), p=r.randint(1, 400), n=r.randint(1, 900))

    def add(self, service, t, text):
        self.log[service].append((t, self.rnd.randint(0, 999), text))

    def pool_errors(self, times):
        for t in times:
            for _ in range(self.rnd.randint(2, 5)):
                u = t + self.rnd.randint(0, 50)
                self.add("order-service", u, f"ERROR [req-{self.rnd.randint(10000, 99999)}] POST /orders 500 {self.rnd.randint(5000, 5009)}ms "
                         "java.sql.SQLTransientConnectionException: HikariPool-1 - Connection is not available, request timed out after 5000ms")

    def pending(self, t, limit, done):
        """order-service bỏ cuộc sau limit ms, payment-service vẫn xong sau done ms."""
        oid, rid = self.rnd.randint(96000, 98999), self.rnd.randint(10000, 99999)
        self.add("order-service", t, f"INFO  [req-{rid}] gọi payment-service cho đơn {oid}")
        self.add("order-service", t + limit // 1000, f"WARN  [req-{rid}] payment-service: Read timed out, giữ đơn {oid} ở PENDING_PAYMENT")
        self.add("payment-service", t + done // 1000, f"INFO  [req-{rid}] POST /payments 200 {done}ms order={oid} status=SUCCESS")

    def write(self, folder):
        r = self.rnd
        for d in ("log", "db", "config"):
            (folder / d).mkdir(parents=True)
        for s, rows in self.log.items():
            (folder / "log" / f"{s}.log").write_text("\n".join(f"{ts(t, ms)} {x}" for t, ms, x in sorted(rows)) + "\n", encoding="utf-8")
        snap, repl = [], []
        for t in range(0, 86400, 900):
            sl, ac = self.sleep(t), self.active(t)
            snap += [f"== {ts(t)[:19]} PROCESSLIST", "Id     User          Command  Time  State      Info"]
            rows = [(r.randint(1000, 9999), "order_svc", "Sleep", a, "", "NULL") for a in self.ages(t, sl)]
            rows += [(r.randint(1000, 9999), "order_svc", "Query", 0, "executing", self.fill(r.choice(["INSERT INTO orders ...", "SELECT * FROM orders WHERE id={id}", "UPDATE inventory SET qty=qty-1 WHERE product_id={p}"]))) for _ in range(ac)]
            rows += [(r.randint(1000, 9999), u, "Sleep", r.randint(0, 50), "", "NULL") for u in ("payment_svc", "customer_svc", "catalog_svc") for _ in range(r.randint(3, 6))]
            snap += [f"{i:<6} {u:<13} {c:<8} {a:<5} {st:<10} {q}" for i, u, c, a, st, q in rows]
            snap += self.extra_db.get(t, ["-- INNODB: không có giao dịch quá 1 giây, không có lock đang chờ"])
            snap.append(f"-- Threads_connected {len(rows) + r.randint(4, 9)} / 500. Đĩa đã dùng {self.disk(t)}%")
            repl.append(f"{ts(t)[:19]}  IO_Running=Yes  SQL_Running=Yes  Seconds_Behind_Source={self.lag(t)}")
        (folder / "db/processlist.txt").write_text("\n".join(snap) + "\n", encoding="utf-8")
        (folder / "db/replica.txt").write_text("\n".join(repl) + "\n", encoding="utf-8")
        slow = ["-- slow query log, ngưỡng 1 giây"] + sorted(
            f"{ts(traffic(r))[:19]}  {r.uniform(1.0, 2.6):.1f}s  rows_examined={r.randint(200000, 900000)}  " + self.fill(r.choice([
                "SELECT * FROM products WHERE name LIKE '%{p}%'", "SELECT COUNT(*) FROM audit_log WHERE actor={c}"])) for _ in range(120))
        (folder / "db/slow.txt").write_text("\n".join(slow) + "\n", encoding="utf-8")
        pay = ["-- payments: completed_at - created_at (giây)", "kỳ              p50   p95"] + [f"{k:<15} {a:<5} {b}" for k, a, b in self.pay_month]
        (folder / "db/payments-stats.txt").write_text("\n".join(pay) + "\n", encoding="utf-8")
        for name, text in self.db_files.items():
            (folder / "db" / name).write_text(text, encoding="utf-8")
        filler = ["logging.level.http: INFO -> WARN", "mail.retry.max: 2 -> 3", "image.thumb.width: 240 -> 320", "session.ttl: 20m -> 30m",
                  "cart.cleanup.cron: 0 */2 -> 0 */3", "catalog.page-size: 20 -> 24", "tomcat.threads.max: 180 -> 200", "metrics.enabled: false -> true"]
        old = [(r.randint(3, 80), r.choice(SERVICES), r.choice(filler)) for _ in range(90)] + self.changes
        (folder / "config/changes.txt").write_text("\n".join(
            f"{(DAY - timedelta(days=d)).date()}  {s:<18} {x}" for d, s, x in sorted(old, key=lambda c: -c[0])) + "\n", encoding="utf-8")
        for s in SERVICES:
            y = ["spring:", "  datasource:", "    write.url: jdbc:mysql://db-main:3306/laptopshop", "    read.url: jdbc:mysql://db-replica:3306/laptopshop",
                 f"    hikari.maximum-pool-size: {self.pool if s == 'order-service' else 20}", "    hikari.connection-timeout: 5000", "    hikari.leak-detection-threshold: 0",
                 "routing:", "  read-only-transactions: read"]
            if s == "order-service":
                y += ["clients:", f"  payment.read-timeout-ms: {self.pay_timeout}", "  inventory.read-timeout-ms: 5000"]
            if s == "catalog-service":
                y += ["cache:", "  product: {enabled: true, ttl: 10m, evict-on-update: true}"]
            if s == "customer-service":
                y += ["cache:", "  profile: " + (self.cache_profile or "{enabled: false}")]
            if s == "report-job":
                y += ["report:", '  cron: "0 0 1 * * *"', f"  zone: {self.report_zone}", "  statuses: [PAID, SHIPPED, DONE]"]
            (folder / f"config/{s}.yml").write_text("\n".join(y) + "\n", encoding="utf-8")
        load = ["giờ    rps trung bình của order-service"] + [
            f"{h:02d}:00  {int(w * 4 * (self.peak if 15 <= h <= 20 else 1))}" for h, w in enumerate([1, 1, 1, 1, 1, 2, 4, 6, 9, 10, 10, 9, 8, 9, 10, 11, 11, 11, 12, 13, 13, 9, 5, 2])]
        (folder / "config/capacity.txt").write_text("\n".join(load) + "\n", encoding="utf-8")

    def ages(self, t, n):
        return [self.rnd.randint(0, 55) for _ in range(n)]


def build(cid):
    d = Day(cid)
    r = d.rnd
    late = [hhmm(h, m) for h in (15, 16, 17, 18, 19, 20) for m in (5, 20, 35, 50)]
    if cid == "THU":
        d.disk = lambda t: 88 if t < hhmm(12) else 95 if t < hhmm(15) else 100
        for t in late:
            d.add("order-service", t, f"ERROR [req-{r.randint(10000, 99999)}] POST /orders 500 12ms java.sql.SQLException: The table 'orders' is full")
    if cid == "L01":  # phiên nghỉ tích dần, mỗi lần xuất hoá đơn mất một; nhiễu: pool vừa bị giảm, tải chiều cao hơn
        leaks = sorted(r.sample(range(hhmm(9, 20), hhmm(16)), 24))
        d.changes = [(0, "order-service", "image 2.18.3 -> 2.19.0 (đổi thư viện xuất hoá đơn)"), (4, "order-service", "hikari.maximum-pool-size: 40 -> 30")]
        d.peak = 1.3
        d.ages = lambda t, n: [t - x for x in leaks if x < t] + [r.randint(0, 55) for _ in range(max(0, min(6, 30 - sum(x < t for x in leaks))))]
        d.active = lambda t: r.randint(1, 3) if t < hhmm(16) else r.randint(0, 2)
        for x in leaks:
            d.add("order-service", x, f"INFO  [req-{r.randint(10000, 99999)}] GET /invoices/{r.randint(93000, 95999)}/export 200 {r.randint(280, 420)}ms")
        d.pool_errors([t for t in late if t >= hhmm(16)] + [hhmm(18, m) for m in (10, 25, 40)] + [hhmm(20, m) for m in (2, 9, 27, 44)])
    if cid == "L02":  # mọi phiên đều bận với lệnh ngắn lúc tải cao; nhiễu: bản mới sáng nay, một lần giữ lock buổi sáng
        d.pool, d.peak = 12, 6
        d.changes = [(0, "order-service", "image 2.18.3 -> 2.19.0 (đổi thư viện xuất hoá đơn)"), (9, "order-service", "hikari.maximum-pool-size: 40 -> 12 (gộp chung mẫu cấu hình)")]
        busy = lambda t: hhmm(15) <= t < hhmm(21)
        d.sleep, d.active = (lambda t: 0 if busy(t) else r.randint(5, 9)), (lambda t: 12 if busy(t) else r.randint(1, 3))
        d.extra_db = {hhmm(9, 30): ["-- INNODB: giao dịch 8841 (report_job) mở 14 giây, 1 phiên chờ lock"]}
        d.pool_errors(late)
    if cid == "L03":  # job đối soát kho mở giao dịch dài lúc phút 15 mỗi 2 giờ; nhiễu: thanh toán chậm lẻ tẻ, truy vấn chậm
        for h in range(8, 22, 2):
            t = hhmm(h, 15)
            d.extra_db[t] = [f"-- INNODB: giao dịch {r.randint(8000, 9999)} (inventory_svc) mở {r.randint(28, 41)} giây, đã khoá 412 dòng bảng inventory, lệnh gần nhất: SELECT ... FOR UPDATE",
                             f"-- INNODB: {r.randint(5, 9)} phiên order_svc chờ lock trên inventory, lâu nhất {r.randint(9, 19)} giây"]
            d.add("inventory-service", t - 20, "INFO  [stock-audit] bắt đầu đối soát kho")
            d.add("inventory-service", t + 25, "INFO  [stock-audit] đối soát xong 412 sản phẩm")
            for _ in range(6):
                d.add("order-service", t + r.randint(0, 24), f"INFO  [req-{r.randint(10000, 99999)}] POST /orders 201 {r.randint(9000, 19500)}ms")
        for _ in range(12):
            d.add("payment-service", traffic(r), f"INFO  [req-{r.randint(10000, 99999)}] POST /payments 200 {r.randint(7000, 8900)}ms")
        d.changes = [(6, "inventory-service", "stock-audit.batch-size: 50 -> 500"), (2, "order-service", "image 2.18.2 -> 2.18.3")]
    if cid == "L04":  # thanh toán vẫn như mọi tháng, timeout bị hạ; nhiễu: GC, bản mới của payment-service
        d.pay_timeout = 4500
        d.changes = [(3, "order-service", "clients.payment.read-timeout-ms: 10000 -> 4500 (giảm thời gian chờ cho khách)"), (1, "payment-service", "image 1.9.0 -> 1.9.1")]
        d.pay_month.append(("2026-12-22", 4.2, 5.1))
        for _ in range(45):
            d.pending(traffic(r), 4500, r.randint(4600, 5300))
        for _ in range(40):
            d.add("payment-service", traffic(r), f"WARN  [gc] pause full {r.randint(700, 1200)}ms")
    if cid == "L05":  # timeout không đổi, thanh toán chậm hẳn từ 13 giờ; nhiễu: timeout từng bị hạ từ lâu
        d.pay_timeout = 6000
        d.changes = [(41, "order-service", "clients.payment.read-timeout-ms: 10000 -> 6000"), (3, "order-service", "clients.inventory.read-timeout-ms: 8000 -> 5000")]
        d.pay_month += [("2026-12-22 sáng", 4.2, 5.1), ("2026-12-22 chiều", 8.8, 11.9)]
        d.log["payment-service"] = [(t, ms, x) for t, ms, x in d.log["payment-service"] if not (t >= hhmm(13) and "POST /payments" in x)]
        for _ in range(55):
            d.pending(r.randint(hhmm(13), hhmm(21)), 6000, r.randint(7600, 12400))
    if cid in ("L06", "L07"):
        for _ in range(30):
            c, t = r.randint(100, 999), r.randint(hhmm(13), hhmm(20))
            d.add("customer-service", t, f"INFO  [req-{r.randint(10000, 99999)}] PUT /customers/{c}/address 200 31ms version=2")
            for gap in (6, 40):
                d.add("customer-service", t + gap, f"INFO  [req-{r.randint(10000, 99999)}] GET /customers/{c} 200 {r.randint(9, 16)}ms version=1")
            if cid == "L06":
                d.add("customer-service", t + 420, f"INFO  [req-{r.randint(10000, 99999)}] GET /customers/{c} 200 13ms version=2")
    if cid == "L06":  # replica trễ suốt buổi chiều; nhiễu: vừa bật cache product, cache hồ sơ đã tắt
        d.lag = lambda t: r.randint(95, 260) if hhmm(12, 45) <= t <= hhmm(20, 30) else r.choice([0, 0, 1])
        d.changes = [(2, "catalog-service", "cache.product.enabled: false -> true"), (12, "customer-service", "cache.profile.enabled: true -> false")]
    if cid == "L07":  # cache hồ sơ 6 giờ, không xoá khi sửa; nhiễu: replica trễ nhưng chỉ lúc 2-3 giờ sáng
        d.lag = lambda t: r.randint(180, 420) if hhmm(2) <= t <= hhmm(3) else r.choice([0, 0, 1])
        d.cache_profile = "{enabled: true, ttl: 6h, evict-on-update: false}"
        d.changes = [(5, "customer-service", "cache.profile: tắt -> bật, ttl 6h"), (1, "customer-service", "image 3.4.0 -> 3.4.1")]
    if cid == "L08":  # job lấy ngày theo UTC; nhiễu: job thử lại, có đơn huỷ
        d.report_zone = "UTC"
        d.changes = [(8, "report-job", "chuyển sang mẫu cấu hình chung, zone: Asia/Ho_Chi_Minh -> UTC"), (1, "report-job", "statuses: [PAID, SHIPPED, DONE] (không đổi)")]
        d.add("report-job", hhmm(8), "INFO  [report] báo cáo ngày 2026-12-21: created_at từ 2026-12-21 07:00:00 đến 2026-12-22 07:00:00 (giờ database), 2611 đơn")
        d.db_files["orders-by-hour.txt"] = ("-- đơn PAID, SHIPPED, DONE theo giờ database (+07:00)\n-- kế toán đếm từ 2026-12-21 00:00 đến 24:00: 2574 đơn\n"
                                            "2026-12-21 00:00-07:00   118\n2026-12-21 07:00-24:00  2456\n2026-12-22 00:00-07:00   155\n")
    return d


if __name__ == "__main__":
    shutil.rmtree(DEST, ignore_errors=True)
    for cid in CASES:
        build(cid).write(DEST / "sources" / cid)
    (DEST / "incidents.jsonl").write_text("".join(json.dumps({"id": c, "ticket": f"[Báo ngày 22/12/2026] {t}"}, ensure_ascii=False) + "\n" for c, (_, t) in CASES.items()), encoding="utf-8")
    (DEST / "answers.json").write_text(json.dumps({c: a for c, (a, _) in CASES.items()}, indent=2) + "\n", encoding="utf-8")

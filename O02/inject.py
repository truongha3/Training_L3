#!/usr/bin/env python3
"""O02: bơm lỗi vào tool, ghi log, dựng RESULT.md.

    python3 inject.py tool     phần tool: so chính sách retry với bản ngây thơ, không gọi model
    python3 inject.py triage   phần cả hệ: chạy hệ O01 với Claude thật, bỏ qua kịch bản đã có kết quả
    python3 inject.py triage --force   như trên, chạy lại cả kịch bản đã có
    python3 inject.py report   chỉ dựng RESULT.md
"""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import gateway
import triage
from budget import Budget
from retry import CAP, MAX_RETRIES, ToolError, call_with_retry

HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("LAB_OUT", HERE))  # đổi nơi ghi khi chạy thử
OUT, LOGS = LAB / "outputs", LAB / "logs"
SOURCES = triage.workers.DATA / "sources"
INCIDENT = "INC-04"  # cần ghép log, db và config
DB, TICKET = f"GET /sources/{INCIDENT}/db", "POST /tickets"
PARALLEL = 2  # số kịch bản gọi Claude cùng lúc, mỗi kịch bản có tối đa 3 worker
HANG = {"hang": gateway.TOOL_TIMEOUT * 2}

# tên: (mô tả, lỗi bơm vào, request, có idempotency key không)
TOOL_CASES = {
    "429-hai-lan": ("429 hai lần, Retry-After 1 giây", {DB: [{"status": 429, "retry_after": 1}] * 2}, DB, False),
    "503-mai": ("503 không bao giờ hết", {DB: [{"status": 503, "always": True}]}, DB, False),
    "retry-after-dai": ("429, Retry-After 120 giây", {DB: [{"status": 429, "retry_after": 120, "always": True}]}, DB, False),
    "403": ("403 không có quyền", {DB: [{"status": 403, "always": True}]}, DB, False),
    "404": ("404 không có nguồn này", {}, "GET /sources/INC-99/db", False),
    "ghi-timeout": ("ghi xong mới treo", {TICKET: [HANG]}, TICKET, True),
    "ghi-timeout-khong-key": ("ghi xong mới treo, chính sách cũng không có key", {TICKET: [HANG]}, TICKET, False),
}
NORMAL = {"tokens": 400_000, "usd": 1.0, "seconds": 300, "steps": 30}
# tên: (mô tả, lỗi bơm vào, ngân sách)
TRIAGE_CASES = {
    "429-hai-lan": ("đọc db gặp 429 hai lần", {DB: [{"status": 429, "retry_after": 1}] * 2}, NORMAL),
    "403": ("đọc db luôn bị 403", {DB: [{"status": 403, "always": True}]}, NORMAL),
    "ghi-timeout": ("tạo ticket ghi xong mới treo", {TICKET: [HANG]}, NORMAL),
    "ngan-sach-thap": ("không lỗi, trần token thấp", {}, dict(NORMAL, tokens=60_000)),
    "ngan-sach-rat-thap": ("không lỗi, trần token rất thấp, không đủ để tổng hợp", {}, dict(NORMAL, tokens=30_000)),
    "chi-phi-thap": ("không lỗi, trần tiền thấp", {}, dict(NORMAL, usd=0.16)),
}


class Log:
    def __init__(self, name):
        self.f, self.t0 = open(LOGS / f"{name}.jsonl", "w", encoding="utf-8"), time.monotonic()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.f.close()

    def __call__(self, event, **kv):
        self.f.write(json.dumps(dict({"t": round(time.monotonic() - self.t0, 2), "event": event}, **kv), ensure_ascii=False) + "\n")
        self.f.flush()


def save(name, data):
    (OUT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


async def naive_retry(fn, name, log):
    """Bản để so: lỗi nào cũng thử lại ngay, không chờ, không phân loại, không idempotency key."""
    for attempt in range(1, MAX_RETRIES + 2):
        try:
            return await fn()
        except Exception as e:
            log("tool_error", tool=name, attempt=attempt, error=str(e), decision="thử lại" if attempt <= MAX_RETRIES else "bỏ")
            if attempt > MAX_RETRIES:
                raise


async def tool_case(name, mode):
    desc, faults, request, with_key = TOOL_CASES[name]
    method, path = request.split()
    run = f"tool-{name}-{mode}"
    body = {"incident": INCIDENT, "cause": "thử"} if method == "POST" else None
    key = f"{run}:create_ticket" if with_key and mode == "chinh-sach" else None
    with gateway.Gateway(SOURCES, faults) as gw, Log(run) as log:
        log("start", case=desc, mode=mode)
        fn = lambda: gateway.send(method, gw.url + path, body, key)
        t0 = time.monotonic()
        try:
            if mode == "ngay-tho":
                await naive_retry(fn, request, log)
            else:
                await call_with_retry(fn, request, log, Budget(0, 60, 20), side_effect=method == "POST", key=key)
            result = "thành công"
        except ToolError as e:
            result = "chưa rõ đã ghi chưa, báo người" if e.unclear and method == "POST" else f"dừng ({e.kind})"
        except Exception as e:
            result = f"lỗi: {e}"
        data = {"case": name, "mode": mode, "result": result, "requests": len(gw.requests), "tickets": len(gw.tickets),
                "seconds": round(time.monotonic() - t0, 1), "server_saw": gw.requests}
        log("end", **data)
    save(run, data)
    print(f"{run}: {result}, {data['requests']} request, {data['tickets']} ticket, {data['seconds']}s", flush=True)


async def run_tool():
    # Mỗi ca có gateway và log riêng nên chạy cùng lúc được.
    await asyncio.gather(*(tool_case(n, m) for n in TOOL_CASES for m in ("ngay-tho", "chinh-sach")))


async def run_triage(force):
    lines = (triage.workers.DATA / "incidents.jsonl").read_text(encoding="utf-8").splitlines()
    incident = next(i for i in map(json.loads, lines) if i["id"] == INCIDENT)
    slots = asyncio.Semaphore(PARALLEL)

    async def one(name):
        desc, faults, limits = TRIAGE_CASES[name]
        run = f"triage-{name}"
        if not force and (OUT / f"{run}.json").exists():
            return print(f"{run}: đã có, bỏ qua")
        async with slots:
            with gateway.Gateway(SOURCES, faults) as gw, Log(run) as log:
                log("start", case=desc, incident=incident, model=triage.llm.MODEL, limits=limits)
                r = await triage.triage(incident, gw.url, Budget(**limits), log, run_id=run)
                r.update(server_saw=gw.requests, tickets_on_server=gw.tickets)
        if r["status"] == "loi" and not r["problems"]:
            return f"{run}: không gọi được model, không lưu kết quả. Xem logs/{run}.jsonl"
        save(run, r)
        print(f"{run}: {r['status']} {r['cause']}, {r['budget']['used']}", flush=True)

    failed = [x for x in await asyncio.gather(*map(one, TRIAGE_CASES)) if x]
    if failed:
        sys.exit("\n".join(failed))


def cell(s):
    return str(s).replace("|", "/").replace("\n", " ")


def money(used, limit):
    """Kịch bản chạy trước khi có trần tiền thì không có số này."""
    return f"{used['usd']:.3f} trên {limit['usd']:.2f}" if "usd" in used else "không đo"


def events(run):
    return [json.loads(x) for x in (LOGS / f"{run}.jsonl").read_text(encoding="utf-8").splitlines()]


def error_table(run):
    md = ["| Giây | Tool | Lần | Kết quả | Loại | Quyết định | Chờ (giây) |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for e in events(run):
        if e["event"] == "tool_error":
            md.append(f"| {e['t']} | {e['tool']} | {e['attempt']} | {cell(e['error'])[:90]} | {e['kind']} | {e['decision']} | {e['wait'] or ''} |")
        elif e["event"] == "tool_ok":
            md.append(f"| {e['t']} | {e['tool']} | {e['attempt']} | thành công | | | |")
    return md


def proof(name, r):
    """Kịch bản có thật sự xảy ra và hệ xử lý đúng không. Đọc từ phía server, không tin lời client."""
    db = [q["status"] for q in r["server_saw"] if q["request"] == DB]
    post = [q for q in r["server_saw"] if q["request"] == TICKET]
    if name == "ngan-sach-thap":
        return (r["status"] == "budget_exhausted" and not post) if r["budget"]["exhausted"] else None
    if name == "chi-phi-thap":  # phải dừng vì tiền, không phải vì chiều khác
        reached = (r["budget"]["exhausted"] or "").startswith("hết tiền")
        return (r["status"] == "budget_exhausted" and not post) if reached else None
    if name == "ngan-sach-rat-thap":  # phải có worker xong mà bước tổng hợp không chạy
        reached = r["budget"]["exhausted"] and r["partial"]["workers_done"] and r["basis"] != "bước tổng hợp"
        return (r["status"] == "budget_exhausted" and not post) if reached else None
    if name == "ghi-timeout":
        return (len(post) == 2 and len(r["tickets_on_server"]) == 1) if post else None
    if not db:
        return None  # kế hoạch không giao việc xem db nên lỗi chưa được bơm
    return db[:3] == [429, 429, 200] if name == "429-hai-lan" else (set(db) == {403} and r["needs_human"])


def report():
    names = [f"tool-{n}-{m}" for n in TOOL_CASES for m in ("ngay-tho", "chinh-sach")] + [f"triage-{n}" for n in TRIAGE_CASES]
    missing = [n for n in names if not (OUT / f"{n}.json").exists()]
    if missing:
        sys.exit("Chưa đủ kết quả, thiếu: " + ", ".join(missing))
    load = lambda n: json.loads((OUT / f"{n}.json").read_text(encoding="utf-8"))
    log_link = lambda n: f"[log](logs/{n}.jsonl)"
    md = ["# O02 · Retry và ngân sách", "",
          "Sinh bằng `inject.py report` từ `outputs/` và `logs/`. Dữ liệu sự cố và dịch vụ là giả lập, lỗi do gateway trên máy bơm vào.", "",
          "## 1. Từng loại lỗi ở mức tool", "",
          f"Bản ngây thơ thử lại ngay mọi lỗi, tối đa {MAX_RETRIES} lần, không key. Chính sách là `retry.py`: thử lại tối đa {MAX_RETRIES} lần, "
          f"backoff có jitter (trần {CAP:.0f} giây khi không có Retry-After). Số request và số ticket đếm ở phía server.", "",
          "| Lỗi bơm vào | Bản | Request | Ticket tạo ra | Giây | Kết quả | |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for n, (desc, _, request, _) in TOOL_CASES.items():
        for m, label in (("ngay-tho", "ngây thơ, không key"), ("chinh-sach", "chính sách")):
            r = load(f"tool-{n}-{m}")
            tickets = r["tickets"] if request == TICKET else "-"
            md.append(f"| {desc} | {label} | {r['requests']} | {tickets} | {r['seconds']} | {cell(r['result'])} | {log_link(f'tool-{n}-{m}')} |")

    data = {n: load(f"triage-{n}") for n in TRIAGE_CASES}
    models = sorted({m for n in TRIAGE_CASES for e in events(f"triage-{n}") for m in e.get("models", [])})
    answer = json.loads((triage.workers.DATA / "answers.json").read_text(encoding="utf-8"))[INCIDENT]["cause"]
    md += ["", "## 2. Cả hệ điều phối khi tool lỗi", "",
           f"Hệ của O01 chạy trên sự cố {INCIDENT}, model {', '.join(models) or 'không rõ'}, mỗi kịch bản một lần. Đáp án: `{answer}`.", "",
           "| Kịch bản | Trạng thái | Nguyên nhân trả ra | Dựa vào | Cần người | Ticket trên server | Token | USD | Bước | Xử lý đúng | |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    verdict = {True: "đạt", False: "CHƯA", None: "lỗi chưa xảy ra, chưa chứng minh được"}
    for n, (desc, _, _) in TRIAGE_CASES.items():
        r = data[n]
        used, limit = r["budget"]["used"], r["budget"]["limit"]
        md.append(f"| {desc} | `{r['status']}` | `{r['cause']}` | {r['basis']} | {'có' if r['needs_human'] else 'không'} | "
                  f"{len(r['tickets_on_server'])} | {used['tokens']} trên {limit['tokens']} | {money(used, limit)} | {used['steps']} trên {limit['steps']} | "
                  f"{verdict[proof(n, r)]} | {log_link(f'triage-{n}')} |")
    asked = sum(e["event"] == "model_output_error" for n in TRIAGE_CASES for e in events(f"triage-{n}"))
    md += ["", f"Số lần output của worker có trích dẫn sai trong mọi kịch bản: {asked} (chi tiết: sự kiện `model_output_error` trong log)."]
    for n in ("429-hai-lan", "403", "ghi-timeout"):
        md += ["", f"### Log tool: {TRIAGE_CASES[n][0]}", ""] + error_table(f"triage-{n}")
    for n in ("ngan-sach-thap", "ngan-sach-rat-thap", "chi-phi-thap"):
        low = data[n]
        md += ["", f"### Kết quả khi hết ngân sách: {TRIAGE_CASES[n][0]}", ""]
        if low["budget"]["exhausted"]:
            p = low["partial"]
            md += [f"- Lý do dừng: {low['budget']['exhausted']}.",
                   f"- Trả về: `{low['status']}`, nguyên nhân `{low['cause']}`, {low['basis']}.",
                   f"- Worker đã xong: {', '.join(w['source'] for w in p['workers_done']) or 'không có'}. Chưa có kết quả: {', '.join(p['workers_missing']) or 'không có'}.",
                   *(f"- Giữ lại {len(w['findings'])} phát hiện từ {w['source']}, ví dụ: {cell(w['findings'][0]['claim'])}"
                     for w in p["workers_done"] if w["findings"]),
                   f"- Toàn bộ phát hiện nằm trong [outputs/triage-{n}.json](outputs/triage-{n}.json), mục `partial`.",
                   f"- Không tạo ticket khi hết ngân sách: {len(low['tickets_on_server'])} ticket trên server."]
        else:
            md.append("Lần này không chạm trần, chưa chứng minh được gì.")
    (LAB / "RESULT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    what = sys.argv[1:]
    if what not in (["tool"], ["triage"], ["triage", "--force"], ["report"]):
        sys.exit(__doc__)
    OUT.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    if what == ["report"]:
        report()
    else:
        asyncio.run(run_tool() if what == ["tool"] else run_triage(force="--force" in what))

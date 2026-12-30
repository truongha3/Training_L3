#!/usr/bin/env python3
"""O01: chạy routing rồi orchestrator trên cùng bộ sự cố, so kết quả.

    python3 run.py            chạy các ca chưa có trong outputs/, rồi dựng RESULT.md
    python3 run.py --force    xoá outputs/ và logs/, chạy lại từ đầu
    python3 run.py report     chỉ dựng RESULT.md
"""
import asyncio
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import llm
import orchestrator
import router
import workers

HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("LAB_OUT", HERE))  # đổi nơi ghi khi chạy thử
OUT, LOGS = LAB / "outputs", LAB / "logs"
SYSTEMS = ("router", "orchestrator")
GROUPS = {"mot": "Một nguồn là đủ", "nhieu": "Cần ghép nhiều nguồn", "khong_du": "Không đủ bằng chứng"}
FORCED = ("ep-timeout", "INC-04", {"db": 1})  # ca thử lỗi: worker db chỉ được 1 giây
AT_ONCE = {"router": 6, "orchestrator": 3}  # số sự cố chạy cùng lúc, để không quá 9 tiến trình claude
WORTH_IT = 2  # đặt trước khi chạy: orchestrator phải đúng thêm ít nhất 2 ca mới coi là đáng


def incidents():
    return [json.loads(x) for x in (HERE / "data/incidents.jsonl").read_text(encoding="utf-8").splitlines()]


async def one(system, incident, timeouts=None):
    name = f"{system}-{incident['id']}"
    dest = OUT / f"{name}.json"
    if dest.exists():
        return print(f"{name}: đã có, bỏ qua")
    t0 = time.monotonic()
    with open(LOGS / f"{name}.jsonl", "w", encoding="utf-8") as f:
        def log(event, **kv):
            f.write(json.dumps(dict({"t": round(time.monotonic() - t0, 1), "event": event}, **kv), ensure_ascii=False) + "\n")
            f.flush()

        log("start", system=system, incident=incident, model=llm.MODEL, forced_timeouts=timeouts)
        if system == "router":
            r = await router.run(incident, log)
        else:
            r = await orchestrator.run(incident, log, timeouts=timeouts)
        seconds = round(time.monotonic() - t0, 1)
        log("end", cause=r["cause"], status=r["status"], seconds=seconds)
    dest.write_text(json.dumps(dict({"system": system, "incident": incident["id"], "seconds": seconds}, **r),
                               ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{name}: {r['status']} {r['cause']} {seconds:.0f}s", flush=True)


async def run_all():
    OUT.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        ping = await llm.ask("Trả ok=true.", "Trả lời theo schema.", {
            "type": "object", "required": ["ok"], "properties": {"ok": {"type": "boolean"}}}, cwd=tmp)
    if ping["status"] != "ok":
        sys.exit(f"Không gọi được claude: {ping['error']}")
    # Routing chạy hết trước rồi mới tới orchestrator. Đồng hồ của mỗi ca chỉ chạy khi ca đó tới lượt.
    name, iid, timeouts = FORCED
    jobs = {s: [(s, i, None) for i in incidents()] for s in SYSTEMS}
    jobs["orchestrator"].append((name, next(i for i in incidents() if i["id"] == iid), timeouts))
    for system in SYSTEMS:
        gate = asyncio.Semaphore(AT_ONCE[system])

        async def turn(job):
            async with gate:
                await one(*job)

        await asyncio.gather(*(turn(j) for j in jobs[system]))


def total(records, key):
    return sum(s[key] or 0 for r in records for s in r["steps"])


def tag(r, answer):
    if r["status"] == "loi":
        return "LỖI"
    if r["cause"] == answer:
        return "đúng"
    return "chưa kết luận" if r["cause"] == workers.UNKNOWN else "SAI"


def cell(s):
    return str(s).replace("|", "/").replace("\n", " ")


def dispatch_table(name):
    ev = [json.loads(x) for x in (LOGS / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]
    md = [f"Sự cố {ev[0]['incident']['id']}: {ev[0]['incident']['ticket']}", "",
          f"Log đầy đủ: [logs/{name}.jsonl](logs/{name}.jsonl)", "", "| Giây | Sự kiện | Nội dung |", "| --- | --- | --- |"]
    for e in ev[1:]:
        if e["event"] == "plan":
            text = f"giao {len(e['tasks'])} việc, bỏ {len(e['dropped'])} việc vượt trần {e['max_workers']}"
        elif e["event"] == "worker_start":
            text = f"{e['worker']} ({e['source']}): {e['question']}"
        elif e["event"] == "worker_end":
            d = e["data"]
            text = f"{e['worker']} ({e['source']}) {e['status']}: " + (
                f"`{d['cause']}`, {len(d['findings'])} phát hiện" if d else e["error"])
        elif e["event"] == "final":
            text = f"`{e['data']['cause']}`: {e['data']['explanation']}" if e["data"] else e["error"]
        else:
            text = f"{e['status']} `{e['cause']}`"
        md.append(f"| {e['t']} | {e['event']} | {cell(text)} |")
    return md


def report():
    answers = json.loads((HERE / "data/answers.json").read_text(encoding="utf-8"))
    missing = [f"{s}-{i}" for s in SYSTEMS for i in answers if not (OUT / f"{s}-{i}.json").exists()]
    if missing:
        sys.exit("Chưa đủ kết quả, thiếu: " + ", ".join(missing))
    load = lambda n: json.loads((OUT / f"{n}.json").read_text(encoding="utf-8"))
    data = {s: {i: load(f"{s}-{i}") for i in answers} for s in SYSTEMS}
    tags = {s: {i: tag(data[s][i], answers[i]["cause"]) for i in answers} for s in SYSTEMS}
    n = len(answers)
    right = {s: sum(t == "đúng" for t in tags[s].values()) for s in SYSTEMS}
    every = [st for s in SYSTEMS for r in data[s].values() for st in r["steps"]]
    models = sorted({m for st in every for m in st.get("models", [])})

    md = ["# O01 · Routing và orchestrator", "",
          f"Sinh bằng `run.py report` từ `outputs/` và `logs/`. Model: {', '.join(models)}. Dữ liệu sự cố là giả lập, mỗi ca chạy một lần.", "",
          "## So hai bản", "", "| | router | orchestrator |", "| --- | --- | --- |"]
    row = lambda label, f: md.append(f"| {label} | " + " | ".join(str(f(s)) for s in SYSTEMS) + " |")
    row("Đúng", lambda s: f"{right[s]}/{n}")
    for g, label in GROUPS.items():
        ids = [i for i in answers if answers[i]["group"] == g]
        row(f"Đúng, nhóm \"{label}\"", lambda s: f"{sum(tags[s][i] == 'đúng' for i in ids)}/{len(ids)}")
    row("Kết luận sai", lambda s: sum(t == "SAI" for t in tags[s].values()))
    row("Chưa kết luận, trong khi có đáp án", lambda s: sum(t == "chưa kết luận" for t in tags[s].values()))
    row("Lỗi", lambda s: sum(t == "LỖI" for t in tags[s].values()))
    row("Số lần gọi `claude -p`", lambda s: total(data[s].values(), "calls"))
    row("Token vào, gồm cache", lambda s: total(data[s].values(), "tokens_in"))
    row("Token ra", lambda s: total(data[s].values(), "tokens_out"))
    row("USD", lambda s: f"{total(data[s].values(), 'usd'):.2f}")
    row("Giây trung bình mỗi ca", lambda s: f"{sum(r['seconds'] for r in data[s].values()) / n:.1f}")
    lost = sum(st["usd"] is None for st in every)
    if lost:
        md += ["", f"{lost} lần gọi bị timeout hoặc lỗi nên không có số token và chi phí. Tổng ở trên thiếu phần này."]

    gain = right["orchestrator"] - right["router"]
    usd = {s: total(data[s].values(), "usd") for s in SYSTEMS}
    ratio = f"{usd['orchestrator'] / usd['router']:.1f} lần" if usd["router"] else "không tính được"
    md += ["", f"**Kết luận theo ngưỡng đặt trước** (orchestrator phải đúng thêm ít nhất {WORTH_IT} ca): "
           f"{'ĐÁNG' if gain >= WORTH_IT else 'KHÔNG ĐÁNG'} trên bộ này. Chênh lệch số ca đúng: {gain:+d}. Chi phí so với router: {ratio}.", "",
           "## Từng sự cố", "", "| Sự cố | Nhóm | Đáp án | Router chọn | Router trả lời | Orchestrator giao | Orchestrator trả lời |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    for i, a in answers.items():
        r, o = data["router"][i], data["orchestrator"][i]
        route = (r["steps"][0]["data"] or {}).get("route", "lỗi")
        given = ", ".join(s["source"] for s in o["steps"] if s["step"] == "worker")
        md.append(f"| {i} | {GROUPS[a['group']]} | `{a['cause']}` | {route} | {tags['router'][i]}: `{r['cause']}` | "
                  f"{given} | {tags['orchestrator'][i]}: `{o['cause']}` |")

    counts = [sum(s["step"] == "worker" for s in r["steps"]) for r in data["orchestrator"].values()]
    wk = [s for s in every if s["step"] == "worker" and s["status"] == "ok"]
    finds = [f for s in wk for f in s["data"]["findings"]]
    tools = sorted({t for s in wk for t in s["tools_available"]})
    md += ["", "## Giới hạn worker", "",
           f"- Trần cứng: {orchestrator.MAX_WORKERS} worker mỗi sự cố, {workers.WORKER_TIMEOUT} giây mỗi worker.",
           f"- Số worker thực tế: nhiều nhất {max(counts)}, trung bình {sum(counts) / n:.1f}. "
           f"Số việc bị cắt vì vượt trần: {sum(len(r['dropped']) for r in data['orchestrator'].values())}.",
           f"- Tool worker có: {', '.join(tools)}. {'CÓ' if set(tools) & {'Agent', 'Task'} else 'Không có'} tool giao việc cho agent khác.",
           f"- Trích dẫn của worker khớp nguyên văn với file: {sum(f['quote_ok'] for f in finds)}/{len(finds)}.", ""]
    multi = [i for i in answers if sum(s["step"] == "worker" for s in data["orchestrator"][i]["steps"]) > 1]
    if multi:
        pick = next((i for i in multi if answers[i]["group"] == "nhieu"), multi[0])
        md += ["## Một lần chia việc cho nhiều worker", ""] + dispatch_table(f"orchestrator-{pick}")
    name, iid, timeouts = FORCED
    if (OUT / f"{name}-{iid}.json").exists():
        f = load(f"{name}-{iid}")
        hit = [s["worker"] for s in f["steps"] if s["step"] == "worker" and s["status"] == "timeout"]
        md += ["", "## Thử lỗi: ép một worker quá giờ", "",
               f"Ca này cố ý chỉ cho worker {', '.join(timeouts)} {list(timeouts.values())[0]} giây, không tính vào bảng so sánh. "
               + (f"Worker quá giờ: {', '.join(hit)}. " if hit else "Lần này không có worker nào quá giờ, chưa chứng minh được gì. ")
               + f"Đáp án `{answers[iid]['cause']}`, hệ trả `{f['cause']}` ({tag(f, answers[iid]['cause'])}).", ""] + dispatch_table(f"{name}-{iid}")
    (LAB / "RESULT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args not in ([], ["--force"], ["report"]):
        sys.exit(__doc__)
    if args != ["report"]:
        if args:
            shutil.rmtree(OUT, ignore_errors=True)
            shutil.rmtree(LOGS, ignore_errors=True)
        asyncio.run(run_all())
    report()

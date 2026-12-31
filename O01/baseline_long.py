#!/usr/bin/env python3
"""So supervisor với một agent trên bộ sự cố log dài (gen_long.py), 8 ca, mỗi bên 3 lần.

Luật chốt trước khi chạy:
- Supervisor HƠN về chất lượng nếu đúng thêm ít nhất 3 trên 24 lần chạy. Lệch dưới 3, theo cả hai chiều, là NGANG NHAU.
- "Đúng" là trùng mã nguyên nhân gốc. Chạy hỏng (timeout, lỗi) tính là không đúng.
- Bộ này chỉ chạy một lần. Không chạy lại riêng ca nào, không sửa đề, prompt hay trần thời gian sau khi có kết quả.
- Prompt, tool và model của hai bên giữ nguyên như O01. Chỉ nâng trần cho cả hai vì dữ liệu dài:
  60 lượt mỗi agent; worker 240 giây; một agent 360 giây, bằng tổng trần của supervisor (60 + 240 + 60).
- Ca THU chỉ để kiểm hạ tầng và ước chi phí, không tính điểm.

    python3 baseline_long.py thu      chạy ca THU mỗi bên một lần
    python3 baseline_long.py          chạy các ca chưa có trong baseline_long/, rồi dựng BASELINE-LONG.md
    python3 baseline_long.py report   chỉ dựng BASELINE-LONG.md
"""
import asyncio
import json
import sys

import baseline
import llm
import orchestrator
import run as o01
import single
import workers

DATA = o01.HERE / "data_long"
REPEAT, MARGIN, AT_ONCE, WORKER_TIMEOUT = 3, 3, 3, 240
workers.DATA, llm.MAX_TURNS, single.TIMEOUT = DATA, 60, 60 + WORKER_TIMEOUT + 60
baseline.OUT = OUT = o01.HERE / "baseline_long"
baseline.SYSTEMS = SYSTEMS = {
    "single": single.run,
    "orchestrator": lambda i, log: orchestrator.run(i, log, timeouts=dict.fromkeys(workers.SOURCES, WORKER_TIMEOUT))}
INCIDENTS = [json.loads(x) for x in (DATA / "incidents.jsonl").read_text(encoding="utf-8").splitlines()]
ANSWERS = json.loads((DATA / "answers.json").read_text(encoding="utf-8"))
SCORED = [i for i in INCIDENTS if i["id"] != "THU"]


async def go(incidents, repeat):
    OUT.mkdir(exist_ok=True)
    gate = asyncio.Semaphore(AT_ONCE)
    await asyncio.gather(*(baseline.one(s, i, k, gate) for k in range(1, repeat + 1) for i in incidents for s in SYSTEMS))


def report():
    ids = [i["id"] for i in SCORED]
    runs = {s: {i: [json.loads((OUT / f"{s}-{i}-{k}.json").read_text(encoding="utf-8")) for k in range(1, REPEAT + 1)] for i in ids} for s in SYSTEMS}
    flat = {s: [r for rs in runs[s].values() for r in rs] for s in SYSTEMS}
    tags = {s: {i: [o01.tag(r, ANSWERS[i]) for r in rs] for i, rs in runs[s].items()} for s in SYSTEMS}
    count = lambda s, label: sum(t == label for ts in tags[s].values() for t in ts)
    n, right = len(ids) * REPEAT, {s: count(s, "đúng") for s in SYSTEMS}
    gain = right["orchestrator"] - right["single"]
    word = "HƠN" if gain >= MARGIN else "KÉM" if gain <= -MARGIN else "NGANG NHAU"
    tok = {s: o01.total(flat[s], "tokens_in") + o01.total(flat[s], "tokens_out") for s in SYSTEMS}
    usd = {s: o01.total(flat[s], "usd") for s in SYSTEMS}
    steps = [st for s in SYSTEMS for r in flat[s] for st in r["steps"]]
    md = ["# Supervisor so với một agent, sự cố log dài", "",
          f"Sinh bằng `baseline_long.py report` từ `baseline_long/`. Model: {', '.join(sorted({m for st in steps for m in st.get('models', [])}))}. "
          f"{len(ids)} sự cố giả lập, khoảng 600 KB mỗi ca, mỗi bên {REPEAT} lần. Luật thắng thua chốt trước khi chạy, ghi ở đầu script.", "",
          "| | Một agent | Supervisor |", "| --- | --- | --- |"]
    row = lambda label, f: md.append(f"| {label} | {f('single')} | {f('orchestrator')} |")
    row("Đúng", lambda s: f"{right[s]}/{n}")
    row("Kết luận sai", lambda s: count(s, "SAI"))
    row("Chưa kết luận, trong khi có đáp án", lambda s: count(s, "chưa kết luận"))
    row("Lỗi", lambda s: count(s, "LỖI"))
    row("Token trung bình mỗi ca, gồm cache", lambda s: tok[s] // n)
    row("USD tổng", lambda s: f"{usd[s]:.2f}")
    row("Giây trung bình mỗi ca", lambda s: f"{sum(r['seconds'] for r in flat[s]) / n:.1f}")
    row("Lần gọi không có số token (timeout, lỗi)", lambda s: sum(st["usd"] is None for r in flat[s] for st in r["steps"]))
    md += ["", f"**Theo luật đã chốt: supervisor {word}** so với một agent (lệch {gain:+d} trên {n} lần, ngưỡng {MARGIN}). "
           f"Supervisor tốn gấp {tok['orchestrator'] / tok['single']:.1f} lần token và {usd['orchestrator'] / usd['single']:.1f} lần tiền.", "",
           "| Sự cố | Đáp án | Một agent | Supervisor |", "| --- | --- | --- | --- |"]
    said = lambda s, i: ", ".join(t if t in ("đúng", "LỖI") else f"{t} `{r['cause']}`" for t, r in zip(tags[s][i], runs[s][i]))
    md += [f"| {i} | `{ANSWERS[i]}` | {said('single', i)} | {said('orchestrator', i)} |" for i in ids]
    (o01.HERE / "BASELINE-LONG.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["thu"], ["report"]):
        sys.exit(__doc__)
    if sys.argv[1:] == ["thu"]:
        asyncio.run(go([i for i in INCIDENTS if i["id"] == "THU"], 1))
    else:
        if not sys.argv[1:]:
            asyncio.run(go(SCORED, REPEAT))
        report()

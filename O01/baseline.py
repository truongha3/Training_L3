#!/usr/bin/env python3
"""So supervisor (orchestrator.py) với một agent (single.py) trên 10 sự cố của O01, mỗi bên 3 lần.

Luật chốt trước khi chạy:
- Supervisor HƠN về chất lượng nếu đúng thêm ít nhất 3 trên 30 lần chạy.
- Lệch dưới 3 lần, theo cả hai chiều, là NGANG NHAU. Khi đó chọn bên tốn ít token hơn.
- Chạy hỏng (timeout, lỗi) tính là không đúng. Không chạy lại riêng ca nào, không sửa prompt sau khi có kết quả.

    python3 baseline.py          chạy các ca chưa có trong baseline/, rồi dựng BASELINE.md
    python3 baseline.py report   chỉ dựng BASELINE.md
"""
import asyncio
import json
import sys
import time

import orchestrator
import run as o01
import single

OUT = o01.HERE / "baseline"
SYSTEMS = {"single": single.run, "orchestrator": orchestrator.run}
REPEAT, MARGIN = 3, 3
AT_ONCE = 4


async def one(system, incident, k, gate):
    dest = OUT / f"{system}-{incident['id']}-{k}.json"
    if dest.exists():
        return
    async with gate:
        t0 = time.monotonic()
        r = await SYSTEMS[system](incident, lambda *a, **kv: None)
        seconds = round(time.monotonic() - t0, 1)
    dest.write_text(json.dumps(dict({"system": system, "incident": incident["id"], "run": k, "seconds": seconds}, **r),
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{dest.stem}: {r['status']} {r['cause']} {seconds:.0f}s", flush=True)


async def run_all():
    OUT.mkdir(exist_ok=True)
    gate = asyncio.Semaphore(AT_ONCE)
    # Xen kẽ hai bên để cùng chịu tải máy và tải API như nhau.
    await asyncio.gather(*(one(s, i, k, gate) for k in range(1, REPEAT + 1) for i in o01.incidents() for s in SYSTEMS))


def verdict(right):
    gain = right["orchestrator"] - right["single"]
    return "HƠN" if gain >= MARGIN else "KÉM" if gain <= -MARGIN else "NGANG NHAU"


def report():
    answers = json.loads((o01.HERE / "data/answers.json").read_text(encoding="utf-8"))
    runs = {s: {i: [json.loads((OUT / f"{s}-{i}-{k}.json").read_text(encoding="utf-8")) for k in range(1, REPEAT + 1)]
                for i in answers} for s in SYSTEMS}
    flat = {s: [r for rs in runs[s].values() for r in rs] for s in SYSTEMS}
    tags = {s: {i: [o01.tag(r, answers[i]["cause"]) for r in rs] for i, rs in runs[s].items()} for s in SYSTEMS}
    right = {s: sum(t == "đúng" for ts in tags[s].values() for t in ts) for s in SYSTEMS}
    n = len(answers) * REPEAT
    tok = {s: o01.total(flat[s], "tokens_in") + o01.total(flat[s], "tokens_out") for s in SYSTEMS}
    usd = {s: o01.total(flat[s], "usd") for s in SYSTEMS}
    models = sorted({m for s in SYSTEMS for r in flat[s] for st in r["steps"] for m in st.get("models", [])})
    md = ["# Supervisor so với một agent", "",
          f"Sinh bằng `baseline.py report` từ `baseline/`. Model: {', '.join(models)}. 10 sự cố giả lập của O01, mỗi bên {REPEAT} lần. "
          "Luật thắng thua chốt trước khi chạy, ghi ở đầu script.", "", "| | Một agent | Supervisor |", "| --- | --- | --- |"]
    row = lambda label, f: md.append(f"| {label} | {f('single')} | {f('orchestrator')} |")
    row("Đúng", lambda s: f"{right[s]}/{n}")
    for g, label in o01.GROUPS.items():
        ids = [i for i in answers if answers[i]["group"] == g]
        row(f"Đúng, nhóm \"{label}\"", lambda s: f"{sum(t == 'đúng' for i in ids for t in tags[s][i])}/{len(ids) * REPEAT}")
    for label in ("SAI", "chưa kết luận", "LỖI"):
        row({"SAI": "Kết luận sai", "chưa kết luận": "Chưa kết luận, trong khi có đáp án", "LỖI": "Lỗi"}[label],
            lambda s: sum(t == label for ts in tags[s].values() for t in ts))
    row("Token trung bình mỗi ca, gồm cache", lambda s: tok[s] // n)
    row("USD tổng", lambda s: f"{usd[s]:.2f}")
    row("Giây trung bình mỗi ca", lambda s: f"{sum(r['seconds'] for r in flat[s]) / n:.1f}")
    lost = {s: sum(st["usd"] is None for r in flat[s] for st in r["steps"]) for s in SYSTEMS}
    row("Lần gọi không có số token (timeout, lỗi)", lambda s: lost[s])
    md += ["", f"**Theo luật đã chốt: supervisor {verdict(right)}** so với một agent (lệch {right['orchestrator'] - right['single']:+d} trên {n} lần, "
           f"ngưỡng {MARGIN}). Supervisor tốn gấp {tok['orchestrator'] / tok['single']:.1f} lần token và {usd['orchestrator'] / usd['single']:.1f} lần tiền.",
           "", "| Sự cố | Nhóm | Đáp án | Một agent | Supervisor |", "| --- | --- | --- | --- | --- |"]
    md += [f"| {i} | {o01.GROUPS[a['group']]} | `{a['cause']}` | {', '.join(tags['single'][i])} | {', '.join(tags['orchestrator'][i])} |"
           for i, a in answers.items()]
    (o01.HERE / "BASELINE.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["report"]):
        sys.exit(__doc__)
    if not sys.argv[1:]:
        asyncio.run(run_all())
    report()

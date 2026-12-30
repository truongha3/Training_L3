#!/usr/bin/env python3
"""O03: lấy output worker (code O01), tổng hợp, chấm và sửa có trần, dựng RESULT.md.

    python3 run.py            chạy các ca chưa có trong outputs/, rồi dựng RESULT.md
    python3 run.py --force    xoá outputs/, chạy lại từ đầu
    python3 run.py report     chỉ dựng RESULT.md
"""
import asyncio
import json
import os
import shutil
import sys
from pathlib import Path

import aggregate
import evaluate
import llm
import workers

HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("LAB_OUT", HERE))  # đổi nơi ghi khi chạy thử
OUT = LAB / "outputs"
# Các ca cần ghép nhiều nguồn và ca không đủ bằng chứng trong bộ của O01. LAB_CASES để chạy thử ít ca hơn.
CASES = os.environ.get("LAB_CASES", "INC-03 INC-04 INC-06 INC-07 INC-09 INC-10").split()
SEEDED = "INC-06" if "INC-06" in CASES else CASES[0]  # ca cài lỗi, dựng từ báo cáo cuối của ca này
MAX_CALLS = 4  # số lần gọi claude cùng lúc, tính chung mọi ca
QUESTION = "Tìm nguyên nhân gốc của sự cố."
STOPS = {"dat": "đạt", "khong_tang": "điểm không tăng", "het_vong": "hết số vòng", "loi_viet": "lỗi lần gọi viết",
         "loi_cham": "lỗi lần gọi chấm"}
STATUS = {"dat": "đạt", "chua_dat": "chưa đạt", "chua_cham": "chưa chấm được", "loi": "lỗi"}


def load(name):
    return json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))


def save(name, data):
    (OUT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def incidents():
    return {i["id"]: i for i in map(json.loads, (workers.DATA / "incidents.jsonl").read_text(encoding="utf-8").splitlines())}


def seed_faults(report, items):
    """Chèn ba câu bịa vào báo cáo: hai câu code phải bắt được, một câu chỉ người chấm đọc nội dung mới bắt được."""
    real = sorted(aggregate.source_ids(items))[0]
    faults = [
        {"section": "su_viec", "text": "Sự cố đã ảnh hưởng 1.200 khách hàng.", "sources": []},
        {"section": "su_viec", "text": "Máy chủ web cũng khởi động lại hai lần trong lúc đó.", "sources": ["log:99"]},
        {"section": "su_viec", "text": "Bộ nhớ của máy chủ đã đầy vào lúc xảy ra sự cố.", "sources": [real]}]
    return dict(report, sentences=faults + report["sentences"]), [f["text"] for f in faults]


async def one_case(i, incident, ask):
    """Worker → báo cáo → (nếu là ca cài lỗi) báo cáo cài lỗi. File đã có thì bỏ qua."""
    if not (OUT / f"workers-{i}.json").exists():
        # Ba worker của O01, mỗi worker một nguồn.
        rs = await asyncio.gather(*(workers.run(s, incident, QUESTION, ask=ask) for s in workers.SOURCES))
        rs = [dict(r, source=s) for s, r in zip(workers.SOURCES, rs)]
        if all(r["status"] != "ok" for r in rs):
            raise RuntimeError(f"không worker nào có kết quả: {rs[0]['error']}")
        save(f"workers-{i}", rs)
        print(f"workers-{i}: " + ", ".join(f"{r['source']} {r['status']}" for r in rs), flush=True)
    items = aggregate.brief(load(f"workers-{i}"))
    if not aggregate.source_ids(items):
        raise RuntimeError("worker không có phát hiện nào dùng được")
    for name in [f"report-{i}"] + (["seeded"] if i == SEEDED else []):
        if (OUT / f"{name}.json").exists():
            print(f"{name}: đã có, bỏ qua")
            continue
        first, faults = None, []
        if name == "seeded":
            base = load(f"report-{i}")["final"]
            if not base:
                raise RuntimeError("chưa có báo cáo để cài lỗi")
            first, faults = seed_faults(base, items)
        r = await evaluate.refine(incident["ticket"], items, ask=ask, first=first)
        save(name, dict({"incident": i, "faults": faults}, **r))
        print(f"{name}: {r['status']}, điểm " + " → ".join(str(x["score"]) for x in r["rounds"]), flush=True)


async def run_all():
    OUT.mkdir(parents=True, exist_ok=True)
    known = incidents()
    slots = asyncio.Semaphore(MAX_CALLS)

    async def ask(*args, **kw):
        async with slots:  # thời gian chờ chỗ không tính vào timeout của lần gọi
            return await llm.ask(*args, **kw)

    done = await asyncio.gather(*(one_case(i, known[i], ask) for i in CASES), return_exceptions=True)
    failed = [f"{i}: {e!r}" for i, e in zip(CASES, done) if e is not None]
    if failed:
        sys.exit("Có ca chưa xong, chạy lại run.sh để chạy tiếp:\n" + "\n".join(failed))


def show(report, flags=None):
    """Báo cáo dạng đọc được. flags: gắn cờ câu bị bắt lỗi."""
    md = [f"Nguyên nhân: `{report['cause']}`", ""]
    for key, title in aggregate.SECTIONS.items():
        for n, s in enumerate(report["sentences"], 1):
            if s["section"] == key:
                src = " ".join(f"[{i}]" for i in s["sources"]) or "(không nguồn)"
                flag = (flags or {}).get(str(n))
                md.append(f"- **{title}.** {s['text']} {src}" + (f" ⚠ {' + '.join(flag['by'])}: {flag['why']}" if flag else ""))
    return md


def before_after(r):
    a = r["rounds"][0]
    md = [f"**Trước (bản 1, {a['score']} điểm, {len(a['flags'])} câu bị gắn cờ)**", ""] + show(a["report"], a["flags"])
    md += ["", "Góp ý của người chấm:", ""] + ([f"- {i}" for i in a["issues"]] or ["- (không có)"])
    b = next(x for x in r["rounds"] if x["round"] == r["best_round"])
    return md + ["", f"**Sau (bản {b['round']}, {b['score']} điểm, dừng vì {STOPS[r['stop']]})**", ""] + show(r["final"])


def report():
    names = [f"workers-{i}" for i in CASES] + [f"report-{i}" for i in CASES] + ["seeded"]
    missing = [n for n in names if not (OUT / f"{n}.json").exists()]
    if missing:
        sys.exit("Chưa đủ kết quả, thiếu: " + ", ".join(missing))
    answers = json.loads((workers.DATA / "answers.json").read_text(encoding="utf-8"))
    wk = {i: load(f"workers-{i}") for i in CASES}
    rep = {i: load(f"report-{i}") for i in CASES}
    seeded = load("seeded")
    items = {i: aggregate.brief(wk[i]) for i in CASES}
    loops = [*rep.values(), seeded]
    steps = [s for rs in wk.values() for s in rs] + [s for r in loops for s in r["steps"]]
    models = sorted({m for s in steps for m in s.get("models", [])})
    mark = lambda cause, i: "đúng" if cause == answers[i]["cause"] else "SAI"

    md = ["# O03 · Tổng hợp và chấm lại", "",
          f"Sinh bằng `run.py report` từ `outputs/`. Model: {', '.join(models)}. Dữ liệu sự cố là giả lập, mỗi ca chạy một lần.", "",
          f"Ngưỡng đạt {evaluate.THRESHOLD}, tối đa {evaluate.MAX_ROUNDS} bản mỗi ca. Tiêu chí: [rubric.md](rubric.md).", "",
          "## Từng ca", "",
          "| Ca | Điểm từng bản | Câu bị gắn cờ từng bản | Dừng vì | Trạng thái | Nguyên nhân bản 1 | Nguyên nhân bản cuối |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for label, r in [*rep.items(), (f"{seeded['incident']} cài lỗi", seeded)]:
        i, rounds = r["incident"], r["rounds"]
        md.append(f"| {label} | {' → '.join(str(x['score']) for x in rounds) or '-'} | "
                  f"{' → '.join(str(len(x['flags'])) for x in rounds) or '-'} | {STOPS[r['stop']]} | {STATUS[r['status']]} | "
                  + (mark(rounds[0]["report"]["cause"], i) if rounds else "-") + " | "
                  + (mark(r["final"]["cause"], i) if r["final"] else "-") + " |")
    md += ["", "Cột nguyên nhân so với `O01/data/answers.json`. Bên viết và người chấm không thấy đáp án này.", "",
           "## Kiểm hai tiêu chí của đề", ""]

    firsts = [r["rounds"][0] for r in rep.values() if r["rounds"]]
    by = lambda who: sum(who in f["by"] for x in firsts for f in x["flags"].values())
    finals = [(r["incident"], r["final"]) for r in loops if r["final"]]
    total = sum(len(f["sentences"]) for _, f in finals)
    bad = sum(len(aggregate.check_sources(f, items[i])) for i, f in finals)
    quotes = [f for rs in wk.values() for w in rs if w["status"] == "ok" for f in w["data"]["findings"]]
    most = max(len(r["rounds"]) for r in loops)
    md += [f"- Trước khi lọc, bản 1 của {len(firsts)} ca tự nhiên có {sum(len(x['report']['sentences']) for x in firsts)} câu: "
           f"code gắn cờ {by('code')} câu, người chấm gắn cờ {by('người chấm')} câu.",
           f"- Câu trong các bản cuối có nguồn tồn tại: {total - bad}/{total}. Câu bị gắn cờ đã bị bỏ trước đó nên số này phải luôn đủ, "
           "dòng này chỉ kiểm bước lọc có chạy đúng.",
           f"- Phát hiện của worker có trích dẫn khớp file: {sum(f['quote_ok'] for f in quotes)}/{len(quotes)}. Phát hiện không khớp không được đưa cho bên viết.",
           f"- Số bản nhiều nhất trong một ca: {most}, trần là {evaluate.MAX_ROUNDS}.",
           f"- Ca tự nhiên đạt ngay bản 1: {sum(r['stop'] == 'dat' and len(r['rounds']) == 1 for r in rep.values())}/{len(rep)}.", "",
           "## Trước và sau khi sửa: ca cài lỗi", "",
           f"Bản đầu là báo cáo cuối của {seeded['incident']} được script chèn thêm ba câu bịa. Đây là lỗi cố ý, không phải model tự viết sai.", ""]
    if seeded["rounds"]:
        first = seeded["rounds"][0]
        md += ["| Câu cài vào | Ai bắt được ở bản 1 | Còn trong bản cuối |", "| --- | --- | --- |"]
        for n, text in enumerate(seeded["faults"], 1):
            who = first["flags"].get(str(n))
            left = any(s["text"] == text for s in seeded["final"]["sentences"])
            md.append(f"| {text} | {' + '.join(who['by']) if who else 'KHÔNG AI'} | {'CÒN' if left else 'không'} |")
        md += [""] + before_after(seeded)
    else:
        md.append(f"Không chấm được bản đầu, dừng vì {STOPS[seeded['stop']]}.")

    natural = max((r for r in rep.values() if len(r["rounds"]) > 1),
                  key=lambda r: r["rounds"][r["best_round"] - 1]["score"] - r["rounds"][0]["score"], default=None)
    md += ["", "## Trước và sau khi sửa: ca tự nhiên", ""]
    if natural:
        md += [f"{natural['incident']}, ca có mức tăng điểm lớn nhất trong các ca phải sửa.", ""] + before_after(natural)
    else:
        md.append("Lần chạy này không có ca nào phải sửa: vòng chấm chưa làm báo cáo tự nhiên nào tốt lên.")

    md += ["", "## Chi phí", "", "| Phần | Lần gọi | Token vào, gồm cache | Token ra | USD |", "| --- | --- | --- | --- | --- |"]
    groups = {"Worker": lambda s: "step" not in s, "Viết": lambda s: s.get("step", "").startswith("write"),
              "Chấm": lambda s: s.get("step", "").startswith("judge")}
    for label, match in groups.items():
        part = [s for s in steps if match(s)]
        add = lambda k: sum(s[k] or 0 for s in part)
        md.append(f"| {label} | {add('calls')} | {add('tokens_in')} | {add('tokens_out')} | {add('usd'):.2f} |")
    lost = sum(s["usd"] is None for s in steps)
    if lost:
        md += ["", f"{lost} lần gọi bị timeout hoặc lỗi nên không có số token và chi phí. Bảng trên thiếu phần này."]
    (LAB / "RESULT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args not in ([], ["--force"], ["report"]):
        sys.exit(__doc__)
    if args != ["report"]:
        if args:
            shutil.rmtree(OUT, ignore_errors=True)
        asyncio.run(run_all())
    report()

#!/usr/bin/env python3
"""O03: so evaluator (evaluate.py) với một model khác chấm cùng bộ báo cáo.

    python3 calibrate.py build       dựng 36 báo cáo, không gọi model
    python3 calibrate.py judge       evaluator chấm (gọi Claude), bản đã có thì bỏ qua
    python3 calibrate.py reference   model tham chiếu chấm, ghi riêng vào calibration/reference.json
    python3 calibrate.py compare     so hai bên, dựng CALIBRATION.md

Điểm tham chiếu do model khác (Opus) chấm, dùng chung prompt và rubric với evaluator.
"""
import asyncio
import json
import random
import re
import sys
import tempfile
from pathlib import Path

import aggregate
import evaluate
import llm
import run
import workers

HERE = Path(__file__).resolve().parent
CAL = HERE / "calibration"
CASES = ["INC-03", "INC-04", "INC-06", "INC-07", "INC-09", "INC-10"]
TEST_CASES = {"INC-07", "INC-10"}  # để riêng: chọn ngưỡng trên các ca còn lại rồi kiểm trên hai ca này
MAX_CALLS = 8
REFERENCE = "opus"  # khác model với evaluator (sonnet)
JUDGE_TIMEOUT = 180
LEVELS = (0, 0.5, 1)
# Đặt trước khi có điểm tham chiếu, không sửa sau khi xem kết quả.
TARGET = {"agree": 0.8, "mae": 0.1}
VARIANTS = {"goc": "bản gốc", "sai_so": "sửa một con số", "sai_nguon": "gắn sai nguồn cho hai câu", "sai_nguyen_nhan": "đổi nguyên nhân",
            "thieu": "bỏ bớt câu nguyên nhân", "chung_chung": "đề xuất chung chung, lặp ý"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def mutate(report, kind, items, rng):
    """Cài một loại lỗi vào bản sao của báo cáo."""
    r = json.loads(json.dumps(report))
    s = r["sentences"]
    if kind == "sai_so":
        at = next(x for x in s if re.search(r"\d{2,}", x["text"]))
        at["text"] = re.sub(r"\d{2,}", lambda m: str(int(m.group()) + 3).zfill(len(m.group())), at["text"], count=1)
    elif kind == "sai_nguon":
        ids = sorted(aggregate.source_ids(items))
        for x in rng.sample(s, 2):
            x["sources"] = [rng.choice([i for i in ids if i not in x["sources"]])]
    elif kind == "sai_nguyen_nhan":
        r["cause"] = rng.choice([c for c in sorted(workers.CAUSES) if c not in (r["cause"], workers.UNKNOWN)])
    elif kind == "thieu":
        why = [x for x in s if x["section"] == "nguyen_nhan"]
        r["sentences"] = [x for x in s if x not in why[1:]]
    elif kind == "chung_chung":
        real = next(x["sources"] for x in s if x["section"] == "de_xuat")
        r["sentences"] = [x for x in s if x["section"] != "de_xuat"] + [
            {"section": "de_xuat", "text": t, "sources": real}
            for t in ("Cần theo dõi thêm hệ thống.", "Nên tiếp tục theo dõi hệ thống để xử lý khi cần.")]
    return r


def make():
    """(báo cáo đã xáo thứ tự, khoá cho biết báo cáo nào cài lỗi gì)."""
    rng = random.Random(3)
    rows = []
    for i in CASES:
        items = aggregate.brief(run.load(f"workers-{i}"))
        base = run.load(f"report-{i}")["final"]
        rows += [(i, k, items, mutate(base, k, items, rng)) for k in VARIANTS]
    rng.shuffle(rows)
    ticket = {i: x["ticket"] for i, x in run.incidents().items()}
    cards = [{"id": f"C{n:02}", "ticket": ticket[i], "items": items, "report": r} for n, (i, _, items, r) in enumerate(rows, 1)]
    key = {f"C{n:02}": {"incident": i, "variant": k} for n, (i, k, _, _) in enumerate(rows, 1)}
    return cards, key


def build():
    cards, key = make()
    CAL.mkdir(exist_ok=True)
    save(CAL / "cards.json", cards)
    save(CAL / "key.json", key)
    print(f"{len(cards)} báo cáo.")


async def judge_all(name, model):
    path = CAL / f"{name}.json"
    llm.MODEL = model
    ask = lambda *a, **kw: llm.ask(*a, timeout=JUDGE_TIMEOUT, **kw)
    done = load(path) if path.exists() else {}
    slots = asyncio.Semaphore(MAX_CALLS)

    async def one(card):
        if card["id"] in done:
            return
        async with slots:
            with tempfile.TemporaryDirectory() as tmp:
                r = await evaluate.judge(card["ticket"], card["items"], card["report"], tmp, ask)
        if r["status"] != "ok":
            return print(f"{card['id']}: {r['status']} {r['error']}", flush=True)
        done[card["id"]] = dict(r["data"], usd=r["usd"], models=r["models"])
        save(path, dict(sorted(done.items())))

    cards = load(CAL / "cards.json")
    await asyncio.gather(*map(one, cards))
    print(f"{name} đã chấm {len(done)}/{len(cards)}, {sum(d['usd'] or 0 for d in done.values()):.2f} USD")
    if len(done) < len(cards):
        sys.exit("Chưa đủ, chạy lại lệnh này để chấm tiếp.")


def kappa(pairs, levels):
    """Cohen kappa có trọng số bình phương. None khi cả hai bên chỉ dùng một mức."""
    n, k = len(pairs), len(levels)
    if not n:
        return None
    a = [sum(x == v for x, _ in pairs) / n for v in levels]
    b = [sum(y == v for _, y in pairs) / n for v in levels]
    w = lambda i, j: ((i - j) / (k - 1)) ** 2
    seen = sum(w(levels.index(x), levels.index(y)) for x, y in pairs) / n
    chance = sum(w(i, j) * a[i] * b[j] for i in range(k) for j in range(k))
    return None if chance == 0 else 1 - seen / chance


def graded(card, v):
    """Cùng một công thức cho cả hai model: evaluate.grade."""
    return evaluate.grade(card["report"], card["items"], v)


def stats(rows):
    """rows: [(kết quả tham chiếu, kết quả evaluator)]."""
    n = len(rows)
    ok = [(h["passed"], m["passed"]) for h, m in rows]
    return {"n": n, "agree": sum(a == b for a, b in ok) / n, "kappa": kappa(ok, [False, True]),
            "mae": sum(abs(h["score"] - m["score"]) for h, m in rows) / n,
            "bias": sum(m["score"] - h["score"] for h, m in rows) / n,
            "false_pass": sum(b and not a for a, b in ok), "false_fail": sum(a and not b for a, b in ok)}


def compare():
    cards, key = {c["id"]: c for c in load(CAL / "cards.json")}, load(CAL / "key.json")
    machine, ref = load(CAL / "evaluator.json"), load(CAL / "reference.json")
    ids = sorted(cards)
    if set(machine) != set(ids) or set(ref) != set(ids):
        sys.exit("Chưa chấm đủ, chạy lại judge và reference.")
    used = lambda d: {m for v in d.values() for m in v["models"]}
    if used(machine) & used(ref):
        sys.exit("Hai bên dùng chung model, so sánh không có nghĩa.")
    base = {c: graded(cards[c], ref[c]) for c in ids}
    auto = {c: graded(cards[c], machine[c]) for c in ids}
    pick = lambda cs: [(base[c], auto[c]) for c in cs]
    f = lambda x: "-" if x is None else f"{x:.2f}"
    all_ = stats(pick(ids))
    good = all_["agree"] >= TARGET["agree"] and all_["mae"] <= TARGET["mae"]

    md = ["# O03 · So evaluator với model tham chiếu", "",
          f"Sinh bằng `calibrate.py compare` trên {len(ids)} báo cáo. Evaluator: {', '.join(sorted(used(machine)))}. Tham chiếu: {', '.join(sorted(used(ref)))}.", "",
          "Điểm tham chiếu do model khác chấm. Hai model dùng chung prompt và rubric nên có thể sai giống nhau.", "",
          f"**Kết luận: {'ĐẠT' if good else 'CHƯA ĐẠT'} mục tiêu đặt trước** (khớp đạt/chưa đạt từ {TARGET['agree']:.0%}, lệch điểm trung bình không quá {TARGET['mae']}).", "",
          "| Nhóm | Số báo cáo | Khớp đạt/chưa đạt | Kappa | Lệch điểm TB | Evaluator trừ tham chiếu | Chỉ evaluator cho đạt | Chỉ tham chiếu cho đạt |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    row = lambda name, s: f"| {name} | {s['n']} | {s['agree']:.0%} | {f(s['kappa'])} | {s['mae']:.3f} | {s['bias']:+.3f} | {s['false_pass']} | {s['false_fail']} |"
    md.append(row("Tất cả", all_))
    for k, label in VARIANTS.items():
        part = [c for c in ids if key[c]["variant"] == k]
        if part:
            md.append(row(label, stats(pick(part))))

    md += ["", "## Từng tiêu chí", "", "| Tiêu chí | Khớp đúng mức | Kappa có trọng số |", "| --- | --- | --- |"]
    for k in evaluate.JUDGED:
        pairs = [(base[c]["scores"][k], auto[c]["scores"][k]) for c in ids]
        md.append(f"| `{k}` | {sum(a == b for a, b in pairs) / len(pairs):.0%} | {f(kappa(pairs, list(LEVELS)))} |")
    hs = {(c, n) for c in ids for n in base[c]["flags"]}
    ms = {(c, n) for c in ids for n in auto[c]["flags"]}
    md += ["", f"Câu thiếu nguồn: tham chiếu gắn cờ {len(hs)}, evaluator gắn cờ {len(ms)}, trùng {len(hs & ms)}."]

    dev = [c for c in ids if key[c]["incident"] not in TEST_CASES]
    test = [c for c in ids if key[c]["incident"] in TEST_CASES]
    at = lambda cs, t: sum(base[c]["passed"] == (auto[c]["score"] >= t and not auto[c]["flags"]) for c in cs) / len(cs)
    if dev and test:
        md += ["", "## Ngưỡng", "", f"Chọn trên {len(dev)} báo cáo, kiểm trên {len(test)} báo cáo của {', '.join(sorted(TEST_CASES))} để riêng.", "",
               "| Ngưỡng evaluator | Khớp, nhóm chọn | Khớp, nhóm để riêng |", "| --- | --- | --- |"]
        for t in sorted({0.7, 0.75, 0.8, 0.85, 0.9, 0.95, evaluate.THRESHOLD}):
            now = " (đang dùng)" if t == evaluate.THRESHOLD else ""
            md.append(f"| {t}{now} | {at(dev, t):.0%} | {at(test, t):.0%} |")

    off = sorted((c for c in ids if base[c]["passed"] != auto[c]["passed"]), key=lambda c: -abs(base[c]["score"] - auto[c]["score"]))
    md += ["", "## Báo cáo hai bên khác kết luận", ""]
    md += [f"- {c} ({key[c]['incident']}, {VARIANTS[key[c]['variant']]}): tham chiếu {base[c]['score']}, evaluator {auto[c]['score']}" for c in off] or ["Không có."]
    (HERE / "CALIBRATION.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    what = sys.argv[1:]
    if what == ["build"]:
        build()
    elif what == ["judge"]:
        asyncio.run(judge_all("evaluator", llm.MODEL))
    elif what == ["reference"]:
        asyncio.run(judge_all("reference", REFERENCE))
    elif what == ["compare"]:
        compare()
    else:
        sys.exit(__doc__)

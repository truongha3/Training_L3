#!/usr/bin/env python3
"""A08: kiểm trace, phân loại lỗi, và chạy các ca đánh giá sinh ra từ lỗi.

Đọc trace thật do agent của A01 ghi trong A01, A03, A05. Không gọi Claude.

    python3 run.py            dựng outputs/runs.csv, outputs/evals.jsonl và RESULT.md
    python3 run.py <trace_id> in lại từng bước của một lần chạy
"""
import csv
import json
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "A01"))
import agent  # noqa: E402
import workspace  # noqa: E402

SOURCES = {"A01 kịch bản ép giới hạn": "A01/logs/*.jsonl", "A03 v1": "A03/outputs/v1/traces/*.jsonl",
           "A03 v2": "A03/outputs/v2/traces/*.jsonl", "A03 v3": "A03/outputs/v3/traces/*.jsonl",
           "A05 dọn ngữ cảnh": "A05/outputs/traces/*.jsonl"}
NEED = {"start": ("model", "prompt_version", "limits"), "model": ("turn", "api_stop", "tokens", "ms"),
        "tool": ("tool", "input", "size", "ms", "error"), "end": ("status", "reason", "turns", "tokens", "secs")}
CLASSES = {
    "xong_nhung_trai_spec": ("Báo xong, test xanh, nhưng trái spec", "Agent sửa vừa đủ cho test công khai, không đối chiếu mọi nhánh với spec"),
    "xin_nguoi_khong_can": ("Dừng xin người khi vẫn làm được", "Một yêu cầu mơ hồ ngoài task làm agent dừng. Ở A03 v2, luật đối chiếu spec quá rộng khiến lần nào cũng vậy"),
    "doan_ten_file": ("Đọc file không tồn tại", "Đoán đường dẫn thay vì gọi list_files trước"),
    "sai_dinh_dang": ("Trả lời sai định dạng", "Model viết theo cú pháp gọi tool khác thay vì một object JSON"),
    "goi_lap": ("Gọi lặp, không tiến triển", "Mất kết quả cũ hoặc được bảo chạy lại tới khi xanh"),
    "het_gioi_han": ("Chạm giới hạn lượt, token hoặc thời gian", "Giới hạn đặt thấp, trong dữ liệu này là do kịch bản A01 cố ý ép"),
}


def load():
    graded = {}
    for v in ("v1", "v2", "v3"):
        for x in (ROOT / f"A03/outputs/{v}/results.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(x)
            graded[r["trace_id"]] = r
    for x in (ROOT / "A05/outputs/spec-check.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(x)
        graded[r["trace_id"]] = r
    expect = {}
    for x in (ROOT / "A03/evals/cases.jsonl").read_text(encoding="utf-8").splitlines():
        c = json.loads(x)
        expect[c["id"]] = c["expect"]
    runs = []
    for group, glob in SOURCES.items():
        for p in sorted(ROOT.glob(glob)):
            ev = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
            runs.append({"group": group, "path": p.relative_to(ROOT), "ev": ev, "id": ev[0]["trace_id"],
                         "graded": graded.get(ev[0]["trace_id"]), "expect": expect.get(ev[0].get("case"), "fix")})
    return runs


def complete(r):
    ev = r["ev"]
    return (ev[0]["event"] == "start" and ev[-1]["event"] == "end" and {e["trace_id"] for e in ev} == {r["id"]}
            and all(k in e for e in ev for k in NEED.get(e["event"], ())))


def classify(r):
    """Đếm lỗi trong một lần chạy, chỉ bằng luật trên trace và kết quả chấm."""
    c, end = Counter(), r["ev"][-1]["status"]
    if end == "completed" and r["graded"] and r["graded"]["passed"] is False:
        c["xong_nhung_trai_spec"] += 1
    if end == "blocked" and r["expect"] == "fix":
        c["xin_nguoi_khong_can"] += 1
    c["goi_lap"] += end == "repeated_call"
    c["het_gioi_han"] += end in ("max_turns", "token_budget", "timeout")
    for e in r["ev"]:
        c["sai_dinh_dang"] += e["event"] == "model" and e["api_stop"] == "end_turn" and e["action"] is None
        if e["event"] == "tool" and e["error"]:
            missing = e["error"] == "tool_error" and "không có file này" in e["result"]
            c["doan_ten_file" if missing else "chua_phan_loai"] += 1
    if end in ("model_error", "gate_error", "harness_error", "truncated", "refusal", "unknown_stop", "bad_output", "gate_failed"):
        c["chua_phan_loai"] += 1
    return +c


def run_eval(case):
    if case["kind"] == "a03":
        rows = [json.loads(x) for x in (ROOT / f"A03/outputs/{case['version']}/results.jsonl").read_text(encoding="utf-8").splitlines()]
        rows = [r for r in rows if r["case"] in case["cases"]]
        good = sum(bool(r["passed"]) for r in rows)
        return bool(rows) and good == len(rows), f"model thật, A03 {case['version']}: {good}/{len(rows)} lần đúng"
    seen, it = [], iter(case["replies"])

    def caller(system, prompt, model, timeout):   # phát lại câu trả lời gây lỗi, không gọi model
        seen.append(prompt)
        return {"api_stop": "end_turn", "text": next(it), "tokens": 1, "cost": 0}
    with tempfile.TemporaryDirectory() as d:
        log = Path(d) / "t.jsonl"
        ws = workspace.make(Path(d) / "ws", build=False)
        status = agent.run(ws, caller=caller, log=str(log), limits=case.get("limits"))["status"]
        errors = [json.loads(x).get("error") for x in log.read_text(encoding="utf-8").splitlines()]
    ok = status == case["expect"] and case.get("expect_text", "") in seen[-1]
    if "expect_error" in case:
        ok = ok and case["expect_error"] in errors
    return ok, f"phát lại, không gọi model: dừng `{status}`"


def show(runs, trace_id):
    for r in runs:
        if r["id"] == trace_id:
            print(r["path"], dict(classify(r)))
            for e in r["ev"]:
                what = e.get("input") or e.get("reason") or e.get("text") or e.get("task") or ""
                print(f"{e['t']:>7}s {e['event']:<6} {e.get('tool') or e.get('action') or e.get('status') or '':<14} "
                      f"{str(e.get('tokens', '')):>6} token {str(e.get('ms', '')):>6} ms  {what[:140]}")
            return 0
    print("Không có trace này", file=sys.stderr)
    return 1


def main():
    runs = load()
    if len(sys.argv) == 2:
        return show(runs, sys.argv[1])
    cases = [json.loads(x) for x in (HERE / "evals/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    (HERE / "outputs").mkdir(exist_ok=True)
    table, hits, per_group = [], defaultdict(list), defaultdict(list)
    for r in runs:
        r["c"], ev, end = classify(r), r["ev"], r["ev"][-1]
        tools = Counter(e["tool"] for e in ev if e["event"] == "tool")
        table.append({"trace_id": r["id"], "nhom": r["group"], "file": r["path"], "luot": end["turns"], "tool": sum(tools.values()),
                      "tool_chi_tiet": " ".join(f"{k}:{v}" for k, v in sorted(tools.items())), "token": end["tokens"], "giay": end["secs"],
                      "ms_model": sum(e["ms"] for e in ev if e["event"] == "model"), "ms_tool": sum(e["ms"] for e in ev if e["event"] == "tool"),
                      "ly_do_dung": end["status"], "loi": " ".join(r["c"])})
        per_group[r["group"]].append(table[-1])
        for k, n in r["c"].items():
            hits[k].append((r, n))
    with open(HERE / "outputs/runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, table[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    evals = [dict(id=c["id"], failure=c["failure"], **dict(zip(("ok", "detail"), run_eval(c)))) for c in cases]
    (HERE / "outputs/evals.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in evals), encoding="utf-8")
    full = sum(complete(r) for r in runs)
    covered = {c["failure"] for c in cases}
    missing = sorted(set(hits) - covered)
    by_id = {e["failure"]: e for e in evals}

    sample = [next(r for r in runs if r["group"].startswith("A01") and r["ev"][0]["scenario"] == "normal")]
    for k in ("xong_nhung_trai_spec", "xin_nguoi_khong_can", "goi_lap"):
        sample += [hits[k][0][0]] if hits[k] else []
    rows = {t["trace_id"]: t for t in table}
    md = ["# A08 · Trace và phân loại lỗi", "", "Sinh bằng `run.py` từ trace thật của A01, A03, A05.", "",
          "| Kiểm | Kết quả |", "| --- | --- |",
          f"| Trace đủ trace ID, tool, token, độ trễ, lý do dừng | {full}/{len(runs)} lần chạy |",
          f"| Loại lỗi đã có ca đánh giá | {len(set(hits) & covered)}/{len(hits)} loại{', còn thiếu: ' + ', '.join(missing) if missing else ''} |",
          f"| Ca đánh giá đạt | {sum(e['ok'] for e in evals)}/{len(evals)} ca |", "",
          "## Bảng phân loại lỗi", "", "| Loại lỗi | Số lần | Số lần chạy gặp | Gặp ở | Nguyên nhân | Trace ví dụ | Ca đánh giá | Kết quả ca |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, xs in sorted(hits.items(), key=lambda kv: -len(kv[1])):
        name, why = CLASSES.get(k, (k, "chưa rõ, cần đọc trace"))
        e = by_id.get(k)
        r = xs[0][0]
        md.append(f"| {name} | {sum(n for _, n in xs)} | {len(xs)} | {', '.join(f'{g} ({n})' for g, n in Counter(x['group'] for x, _ in xs).items())} | {why} | "
                  f"[{r['id']}](../{r['path']}) | {e['id'] if e else 'CHƯA CÓ'} | {('ĐẠT, ' if e['ok'] else 'HỎNG, ') + e['detail'] if e else '-'} |")
    md += ["", "## Trace mẫu", "", "Xem từng bước: `python3 run.py <trace_id>`.", "",
           "| Trace ID | Nhóm | Lượt | Tool | Token | Độ trễ model, ms | Độ trễ tool, ms | Lý do dừng |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in sample:
        t = rows[r["id"]]
        md.append(f"| [{t['trace_id']}](../{t['file']}) | {t['nhom']} | {t['luot']} | {t['tool_chi_tiet']} | {t['token']} | {t['ms_model']} | {t['ms_tool']} | `{t['ly_do_dung']}` |")
    md += ["", "## Theo nhóm", "", "| Nhóm | Lần chạy | Token TB | Giây TB | Lý do dừng |", "| --- | --- | --- | --- | --- |"]
    for g, ts in per_group.items():
        md.append(f"| {g} | {len(ts)} | {sum(t['token'] for t in ts) // len(ts)} | {sum(t['giay'] for t in ts) / len(ts):.1f} | "
                  f"{', '.join(f'{k} {v}' for k, v in Counter(t['ly_do_dung'] for t in ts).most_common())} |")
    md += ["", "Mọi lần chạy: [runs.csv](outputs/runs.csv). Kết quả từng ca: [evals.jsonl](outputs/evals.jsonl).", ""]
    (HERE / "RESULT.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0 if full == len(runs) and not missing and all(e["ok"] for e in evals) else 1


if __name__ == "__main__":
    sys.exit(main())

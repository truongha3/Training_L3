#!/usr/bin/env python3
"""P02 (bản v3): so prompt trên holdout và chọn mức effort.

  python3 lab.py sweep     v3 trên dev.jsonl với effort low, medium, high
  python3 lab.py holdout   v1, v2, v3 trên holdout.jsonl, mỗi bản 3 lần, cùng effort đã chọn
  python3 lab.py report    dựng lại RESULT-v3.md từ log, không gọi Claude

Mỗi lần gọi ghi một dòng vào outputs/lab/*.jsonl, kèm id, version và hash của prompt.
"""
import hashlib
import html
import json
import os
import string
import subprocess
import sys
import tempfile
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs" / "lab"
MODEL = os.environ.get("LAB_MODEL", "sonnet")
EFFORTS = ["low", "medium", "high"]
VERSIONS = ["v1", "v2", "v3"]
REPEATS = 3
WORKERS = 4


# ---- Prompt có phiên bản -------------------------------------------------

def load_prompt(key, root=ROOT):
    """Đọc template theo manifest. Hash phủ cả system, user và schema."""
    meta = json.loads((root / "prompts/manifest.json").read_text("utf-8"))[key]
    parts = {k: (root / meta[k]).read_text("utf-8") for k in ("system", "user", "schema")}
    digest = hashlib.sha256("\0".join(parts[k] for k in ("system", "user", "schema")).encode()).hexdigest()
    return {"id": meta["id"], "version": meta["version"], "sha256": digest, **parts}


def escape_user_text(text):
    """Bỏ ký tự vô hình, escape & < > để report không tự đóng được thẻ XML."""
    visible = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return html.escape(visible, quote=False)


def render(template, **variables):
    """Thiếu biến thì KeyError, thừa biến thì ValueError. Mọi giá trị đều được escape."""
    names = {m.group("named") or m.group("braced") for m in string.Template.pattern.finditer(template)}
    extra = set(variables) - names
    if extra:
        raise ValueError(f"Biến không có trong template: {sorted(extra)}")
    return string.Template(template).substitute({k: escape_user_text(v) for k, v in variables.items()})


# ---- Kiểm luật nghiệp vụ sau structured output ----------------------------

def squash(text):
    return " ".join(html.unescape(text).split())


def check(answer, bug_text, schema):
    """Trả danh sách lỗi. Schema đã ép kiểu, nhưng host vẫn kiểm lại enum và luật."""
    if not isinstance(answer, dict):
        return ["không có structured output"]
    props, errors = schema["properties"], []
    if set(answer) != set(schema["required"]):
        return ["sai tập trường"]
    for name, spec in props.items():
        if not isinstance(answer[name], str) or ("enum" in spec and answer[name] not in spec["enum"]):
            errors.append(f"{name} không hợp lệ")
    if errors:
        return errors
    if not answer["reason"].strip():
        errors.append("reason rỗng")
    if len(answer["reason"].split()) > 20:
        errors.append("reason quá 20 từ")
    if answer["category"] == "UNKNOWN" and answer["severity"] != "S4":
        errors.append("UNKNOWN phải là S4")
    if "evidence" in props:
        quote = squash(answer["evidence"])
        if answer["category"] == "UNKNOWN":
            if quote:
                errors.append("UNKNOWN phải để evidence rỗng")
        elif not quote:
            errors.append("thiếu evidence")
        elif quote not in squash(bug_text):
            errors.append("evidence không có trong report")
    return errors


# ---- Gọi model -------------------------------------------------------------

def call(prompt, effort, bug_text):
    cmd = ["claude", "-p", "--model", MODEL, "--effort", effort, "--output-format", "json",
           "--json-schema", prompt["schema"], "--system-prompt", prompt["system"],
           "--tools", "", "--safe-mode", "--no-session-persistence"]
    with tempfile.TemporaryDirectory() as cwd:
        done = subprocess.run(cmd, input=render(prompt["user"], bug_report=bug_text),
                              capture_output=True, text=True, timeout=180, cwd=cwd)
    try:
        body = json.loads(done.stdout)
    except ValueError:
        raise RuntimeError(f"claude -p lỗi: {(done.stderr or done.stdout)[:400]}")
    if body.get("is_error") and body.get("subtype") != "error_max_structured_output_retries":
        raise RuntimeError(f"claude -p lỗi: {str(body.get('result') or body.get('subtype'))[:400]}")
    return body


def run_case(key, effort, trial, row):
    prompt = load_prompt(key)
    body = call(prompt, effort, row["text"])
    answer = body.get("structured_output")
    usage = body.get("usage", {})
    return {"case": row["id"], "trial": trial,
            "prompt_id": prompt["id"], "prompt_version": prompt["version"], "prompt_sha256": prompt["sha256"],
            "model": sorted(body.get("modelUsage", {})), "effort": effort,
            "answer": answer, "errors": check(answer, row["text"], json.loads(prompt["schema"])),
            "output_tokens": usage.get("output_tokens"), "duration_ms": body.get("duration_ms"),
            "cost_usd": body.get("total_cost_usd")}


def rows(name):
    return [json.loads(line) for line in (ROOT / name).read_text("utf-8").splitlines() if line.strip()]


def run_batch(name, key, effort, dataset, repeats):
    jobs = [(t, r) for t in range(1, repeats + 1) for r in rows(dataset)]
    print(f"[{name}] {len(jobs)} lần gọi", file=sys.stderr)
    with ThreadPoolExecutor(WORKERS) as pool:   # lỗi login hoặc hạn mức: dừng, không ghi file dở
        results = list(pool.map(lambda j: run_case(key, effort, *j), jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results), "utf-8")


# ---- Chấm --------------------------------------------------------------------

def score(name, dataset):
    path = OUT / f"{name}.jsonl"
    if not path.exists():
        return None
    gold = {r["id"]: r for r in rows(dataset)}
    log = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    s = dict(n=len(log), valid=0, category=0, severity=0, both=0, abstain=0, abstain_ok=0, answered=0, answered_ok=0,
             gold_unknown=0, trials={}, wrong=[], log=log)
    for r in log:
        g = gold[r["case"]]
        s["gold_unknown"] += g["category"] == "UNKNOWN"
        s["trials"].setdefault(r["trial"], 0)
        if r["errors"]:                         # output không qua kiểm thì không tính là đúng
            s["wrong"].append((r, g))
            continue
        a = r["answer"]
        cat, sev = a["category"] == g["category"], a["severity"] == g["severity"]
        s["valid"] += 1; s["category"] += cat; s["severity"] += sev; s["both"] += cat and sev
        s["trials"][r["trial"]] += cat and sev
        if a["category"] == "UNKNOWN":
            s["abstain"] += 1; s["abstain_ok"] += cat
        else:
            s["answered"] += 1; s["answered_ok"] += cat and sev
        if not (cat and sev):
            s["wrong"].append((r, g))
    return s


def pick_effort(scores):
    """Luật chốt trước khi chạy: mức thấp nhất kém mức tốt nhất không quá 1 câu."""
    best = max(s["both"] for s in scores.values())
    return next(e for e in EFFORTS if e in scores and scores[e]["both"] >= best - 1)


def sweep_scores():
    found = {e: score(f"dev-v3-{e}", "dev.jsonl") for e in EFFORTS}
    return {e: s for e, s in found.items() if s}


def table_row(label, s):
    n, log = s["n"], s["log"]
    tokens = sum(r["output_tokens"] or 0 for r in log) / n
    seconds = sum(r["duration_ms"] or 0 for r in log) / n / 1000
    cost = sum(r["cost_usd"] or 0 for r in log)
    return (f"| {label} | {s['valid']}/{n} | {s['category']}/{n} | {s['severity']}/{n} | {s['both']}/{n} "
            f"| {s['abstain']}/{n} ({s['abstain_ok']}/{s['gold_unknown']} câu UNKNOWN) | {s['answered_ok']}/{s['answered']} "
            f"| {tokens:.0f} | {seconds:.1f} | {cost:.3f} |")


HEAD = ("| {} | Qua kiểm | Category đúng | Severity đúng | Đúng cả hai | Từ chối (đúng/đáp án) | Đúng khi có trả lời "
        "| Token ra TB | Giây TB | USD |\n|---|---|---|---|---|---|---|---|---|---|")


def report():
    lines = ["# P02 · Kết quả prompt v3", "", "Sinh bằng `python3 lab.py report` từ `outputs/lab/`.", ""]
    sweep = sweep_scores()
    if sweep:
        lines += ["## Chọn effort trên dev.jsonl (prompt v3)", "", HEAD.format("Effort")]
        lines += [table_row(e, s) for e, s in sweep.items()]
        lines += ["", f"Luật chọn: mức thấp nhất kém mức tốt nhất không quá 1 câu. Chọn **{pick_effort(sweep)}**.", ""]
    final = {v: score(f"holdout-{v}", "holdout.jsonl") for v in VERSIONS}
    final = {v: s for v, s in final.items() if s}
    if final:
        lines += ["## So phiên bản trên holdout.jsonl", "", HEAD.format("Phiên bản")]
        lines += [table_row(v, s) for v, s in final.items()]
        lines += ["", "Đúng cả hai, theo từng lần chạy:", ""]
        lines += [f"- {v}: " + ", ".join(str(s["trials"][t]) for t in sorted(s["trials"])) for v, s in final.items()]
        lines += ["", "## Prompt đã dùng", "", "| Phiên bản | id | version | sha256 | Model | Effort |", "|---|---|---|---|---|---|"]
        for v, s in final.items():
            for p in sorted({(r["prompt_id"], r["prompt_version"], r["prompt_sha256"][:12], ", ".join(r["model"]), r["effort"]) for r in s["log"]}):
                lines.append(f"| {v} | " + " | ".join(p) + " |")
        lines += ["", "## Câu sai trên holdout", "", "| Phiên bản | Bug | Lần | Đáp án | Model trả | Lỗi kiểm |", "|---|---|---|---|---|---|"]
        for v, s in final.items():
            for r, g in s["wrong"]:
                a = r["answer"] or {}
                lines.append(f"| {v} | {r['case']} | {r['trial']} | {g['category']}/{g['severity']} "
                             f"| {a.get('category')}/{a.get('severity')} | {', '.join(r['errors'])} |")
    (ROOT / "RESULT-v3.md").write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines))


def main(args):
    if not args or any(a not in ("sweep", "holdout", "report") for a in args):
        sys.exit(__doc__)
    if "sweep" in args:
        for e in EFFORTS:
            run_batch(f"dev-v3-{e}", "v3", e, "dev.jsonl", 1)
    if "holdout" in args:
        sweep = sweep_scores()
        if len(sweep) < len(EFFORTS):
            sys.exit("Chạy sweep trước để chọn effort.")
        for v in VERSIONS:
            run_batch(f"holdout-{v}", v, pick_effort(sweep), "holdout.jsonl", REPEATS)
    report()


if __name__ == "__main__":
    main(sys.argv[1:])

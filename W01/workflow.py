#!/usr/bin/env python3
"""W01: ticket → classify → router → extract → generate → review, có cổng kiểm bằng code sau mỗi bước.

    python3 workflow.py all              chạy mọi kịch bản trong scenarios.json rồi dựng RESULT.md
    python3 workflow.py one <ticket.md>  chạy một ticket bất kỳ
    python3 workflow.py report           chỉ dựng lại RESULT.md từ logs/
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("W01_OUT", HERE)).resolve()
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))


def obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def arr(item):
    return {"type": "array", "items": item}


STR = {"type": "string", "minLength": 1}
SCHEMAS = {
    "classify": obj(label={"type": "string", "enum": ["feature", "bug", "chore", "unsure"]},
                    confidence={"type": "number", "minimum": 0, "maximum": 1}, reason=STR),
    "extract": obj(requirements=arr(obj(id=STR, text=STR, quote=STR))),
    "generate": obj(cases=arr(obj(id=STR, requirement=STR, given=STR, when=STR, then=STR))),
    "review": obj(issues=arr(obj(case=STR, severity={"type": "string", "enum": ["blocker", "minor"]}, issue=STR))),
}


class Stop(Exception):
    """Cổng kiểm không cho đi tiếp: output của bước sai."""


class CallError(Exception):
    """Không có output để kiểm: hết giờ, CLI lỗi, hết hạn mức."""

    def __init__(self, msg, meta=None):
        super().__init__(msg)
        self.meta = meta or {}


# ---------- cổng kiểm ----------

def check_schema(v, s, at="output"):
    types = {"object": dict, "array": list, "string": str, "number": (int, float)}
    if not isinstance(v, types[s["type"]]) or isinstance(v, bool):
        raise Stop(f"sai schema: {at} phải là {s['type']}")
    if s["type"] == "object":
        if set(v) != set(s["required"]):
            raise Stop(f"sai schema: {at} thiếu hoặc thừa trường {sorted(set(v) ^ set(s['required']))}")
        for k, sub in s["properties"].items():
            check_schema(v[k], sub, f"{at}.{k}")
    elif s["type"] == "array":
        for i, x in enumerate(v):
            check_schema(x, s["items"], f"{at}[{i}]")
    elif s["type"] == "string":
        if len(v.strip()) < s.get("minLength", 0):
            raise Stop(f"sai schema: {at} rỗng")
        if "enum" in s and v not in s["enum"]:
            raise Stop(f"sai schema: {at} = {v!r} không thuộc {s['enum']}")
    elif not s.get("minimum", v) <= v <= s.get("maximum", v):
        raise Stop(f"sai schema: {at} = {v} ngoài khoảng cho phép")


BULLET = re.compile(r"\s*(?:[-*+•]|\d+[.)])\s+(.+)")


def norm(s):
    # unescape: model có thể trích lại "&lt;" do wrap() sinh ra
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", html.unescape(s))).strip()


def unique_ids(rows, what):
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise Stop(f"trùng id {what}")
    return set(ids)


def gate_extract(out, ctx):
    reqs = out["requirements"]
    if not reqs:
        raise Stop("không có yêu cầu nào kiểm được")
    unique_ids(reqs, "yêu cầu")
    ticket = norm(ctx["ticket"])
    quotes = [norm(r["quote"]) for r in reqs]
    for r, q in zip(reqs, quotes):
        if len(q) < 8 or q not in ticket:
            raise Stop(f"{r['id']}: trích dẫn không có trong ticket: {r['quote']!r}")
    if ctx["route"] == "feature":
        for line in ctx["ticket"].splitlines():
            m = BULLET.match(line)
            if m:
                b = norm(m.group(1))
                if not any(q in b or b in q for q in quotes):
                    raise Stop(f"bỏ sót gạch đầu dòng: {b!r}")


def gate_generate(out, ctx):
    unique_ids(out["cases"], "test case")
    want = {r["id"] for r in ctx["extract"]["requirements"]}
    have = {c["requirement"] for c in out["cases"]}
    if have - want:
        raise Stop(f"test case trỏ tới yêu cầu không tồn tại: {sorted(have - want)}")
    if want - have:
        raise Stop(f"yêu cầu chưa có test case: {sorted(want - have)}")


def gate_review(out, ctx):
    unknown = {i["case"] for i in out["issues"]} - {c["id"] for c in ctx["generate"]["cases"]}
    if unknown:
        raise Stop(f"review nhắc tới test case không tồn tại: {sorted(unknown)}")
    bad = [i for i in out["issues"] if i["severity"] == "blocker"]
    if bad:
        raise Stop("review thấy lỗi nặng: " + "; ".join(f"{i['case']}: {i['issue']}" for i in bad))


GATES = {"classify": lambda out, ctx: None, "extract": gate_extract, "generate": gate_generate, "review": gate_review}


def route(c):
    """Trả (nhánh, lý do). Chỉ nhãn biết trước và đủ chắc mới đi tiếp; còn lại về tay người."""
    if c["label"] == "unsure":
        return "human", f"nhãn unsure: {c['reason']}"
    if c["confidence"] < CFG["min_confidence"]:
        return "human", f"độ chắc {c['confidence']} dưới ngưỡng {CFG['min_confidence']}"
    return {"feature": "feature", "bug": "bug", "chore": "no_tests"}.get(c["label"], "human"), f"nhãn {c['label']}"


# ---------- gọi model ----------

def call_claude(step, system, text):
    """Một lần gọi, không tool, không đọc cấu hình của máy. Trả (output, số liệu)."""
    cmd = ["claude", "-p", "--model", CFG["models"][step], "--system-prompt", system, "--tools", "",
           "--json-schema", json.dumps(SCHEMAS[step]), "--output-format", "json", "--max-turns", "4",
           "--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            p = subprocess.run(cmd, input=text, cwd=tmp, capture_output=True, text=True, timeout=CFG["timeout_s"])
        except subprocess.TimeoutExpired:
            raise CallError(f"quá {CFG['timeout_s']} giây")
    try:
        r = json.loads(p.stdout)
    except ValueError:
        raise CallError(f"claude thoát mã {p.returncode}, không trả JSON")
    u = r.get("usage", {})
    meta = {"models": sorted(r.get("modelUsage", {})), "cost_usd": round(r.get("total_cost_usd", 0), 5),
            "in_tokens": sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                   "cache_read_input_tokens")),
            "out_tokens": u.get("output_tokens", 0)}
    if r.get("is_error") or r.get("subtype") != "success":
        raise CallError(f"claude báo lỗi: {r.get('subtype')} {str(r.get('result', ''))[:200]}", meta)
    return r.get("structured_output"), meta


# ---------- điều phối ----------

TAG = re.compile(r"<(?=\s*/?\s*(?:input|ticket|requirements|cases)\b)", re.I)


def wrap(**parts):
    """Bọc dữ liệu trong thẻ. Thẻ trùng tên nằm trong dữ liệu bị escape để không đóng vùng dữ liệu sớm."""
    def text(v):
        return TAG.sub("&lt;", v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=1))
    return "<input>\n" + "\n".join(f"<{k}>\n{text(v)}\n</{k}>" for k, v in parts.items()) + "\n</input>"


def run(name, ticket, inject=None, call=call_claude):
    """Đường đi do code quyết định. Trả danh sách sự kiện; sự kiện cuối luôn là `end`."""
    inject, log, ctx = inject or {}, [], {"ticket": ticket}

    def step(name_, prompt, text):
        t0, row = time.monotonic(), {"event": "step", "step": name_}
        log.append(row)
        try:
            if name_ in inject:
                row["source"] = "injected"
                out = inject[name_]
            else:
                row["source"] = "model"
                out, meta = call(name_, (HERE / "prompts" / prompt).read_text(encoding="utf-8"), text)
                row.update(meta)
            row["output"] = out
            check_schema(out, SCHEMAS[name_])
            GATES[name_](out, ctx)
            row["gate"] = "pass"
        except Stop as e:
            row.update(gate="stop", reason=str(e))
            raise
        except CallError as e:
            row.update(e.meta, gate="error", reason=str(e))
            raise
        finally:
            row["ms"] = round((time.monotonic() - t0) * 1000)
        ctx[name_] = out
        return out

    def end(status, **kv):
        log.append(dict({"event": "end", "status": status}, **kv))
        return log

    log.append({"event": "start", "name": name, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "chars": len(ticket)})
    if not ticket.strip() or len(ticket) > CFG["max_ticket_chars"]:
        return end("stopped", step="input", reason=f"ticket rỗng hoặc dài quá {CFG['max_ticket_chars']} ký tự")
    try:
        ctx["route"], why = route(step("classify", "classify.md", wrap(ticket=ticket)))
        log.append({"event": "route", "to": ctx["route"], "reason": why})
        if ctx["route"] in ("human", "no_tests"):
            return end(ctx["route"], reason=why)
        reqs = step("extract", f"extract-{ctx['route']}.md", wrap(ticket=ticket))
        cases = step("generate", "generate.md", wrap(requirements=reqs["requirements"]))
        step("review", "review.md", wrap(ticket=ticket, requirements=reqs["requirements"], cases=cases["cases"]))
    except Stop as e:
        return end("stopped", step=log[-1]["step"], reason=str(e))
    except CallError as e:
        return end("error", step=log[-1]["step"], reason=str(e))
    return end("done")


def outcome(log):
    e = log[-1]
    return f"{e['status']}:{e['step']}" if "step" in e else e["status"]


def cell(s):
    return re.sub(r"\s+", " ", str(s)).replace("|", "\\|")


def save(name, log):
    """Ghi log. Chỉ workflow đi hết bốn bước mới có file test case."""
    (OUT / "logs").mkdir(parents=True, exist_ok=True)
    (OUT / "outputs").mkdir(parents=True, exist_ok=True)
    (OUT / "logs" / f"{name}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in log), encoding="utf-8")
    dst = OUT / "outputs" / f"{name}.md"
    if dst.exists():
        dst.unlink()
    if log[-1]["status"] != "done":
        return
    got = {r["step"]: r["output"] for r in log if r["event"] == "step"}
    L = [f"# Test case: {name}", "", "| Yêu cầu | Nội dung | Trích từ ticket |", "| --- | --- | --- |"]
    L += [f"| {cell(r['id'])} | {cell(r['text'])} | {cell(r['quote'])} |" for r in got["extract"]["requirements"]]
    L += ["", "| Test | Yêu cầu | Given | When | Then |", "| --- | --- | --- | --- | --- |"]
    L += ["| " + " | ".join(cell(c[k]) for k in ("id", "requirement", "given", "when", "then")) + " |"
          for c in got["generate"]["cases"]]
    if got["review"]["issues"]:
        L += ["", "Góp ý nhẹ của bước review, chưa sửa:", ""]
        L += [f"- {cell(i['case'])}: {cell(i['issue'])}" for i in got["review"]["issues"]]
    dst.write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------- báo cáo ----------

def scenarios():
    return json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))


def report():
    L, ok, late, missing, cost, by_step = [], 0, 0, [], 0, {}
    S = scenarios()
    for s in S:
        f = OUT / "logs" / f"{s['name']}.jsonl"
        if not f.exists():
            missing.append(s["name"])
            continue
        log = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
        steps = [r for r in log if r["event"] == "step"]
        bad = [i for i, r in enumerate(steps) if r["gate"] != "pass"]
        late += len(steps) - 1 - bad[0] if bad else 0
        got = outcome(log)
        ok += got == s["expect"]
        for r in steps:
            if r["source"] == "model":
                b = by_step.setdefault(r["step"], {"n": 0, "ms": 0, "in": 0, "out": 0, "cost": 0, "models": set()})
                b["n"] += 1
                b["ms"] += r["ms"]
                b["in"] += r.get("in_tokens", 0)
                b["out"] += r.get("out_tokens", 0)
                b["cost"] += r.get("cost_usd", 0)
                b["models"] |= set(r.get("models", []))
                cost += r.get("cost_usd", 0)
        path = " → ".join(r["step"] + (" (cài lỗi)" if r["source"] == "injected" else "") for r in steps)
        L.append(f"| [{s['name']}](logs/{s['name']}.jsonl) | {path} | {got} | {s['expect']} | "
                 f"{'khớp' if got == s['expect'] else 'LỆCH'} | {cell(log[-1].get('reason', ''))} |")
    n = len(S) - len(missing)
    R = ["# Kết quả W01", "", "Sinh bằng `python3 workflow.py report` từ `logs/`. Không sửa tay.", "",
         f"- Kịch bản có kết quả đúng như dự kiến: {ok}/{n}",
         f"- Số bước vẫn chạy sau khi một cổng đã chặn: {late}",
         f"- Tổng chi phí theo CLI báo: {cost:.4f} USD"]
    if missing:
        R.append(f"- Chưa chạy: {', '.join(missing)}")
    R += ["", "| Kịch bản | Các bước đã chạy | Kết thúc | Dự kiến | So | Lý do |", "| --- | --- | --- | --- | --- | --- |"]
    R += L + ["", "`done`: đủ bốn bước, có file trong `outputs/`. `human`: router chuyển cho người. `no_tests`: việc kỹ thuật, "
              "không sinh test. `stopped:<bước>`: cổng sau bước đó chặn. `error:<bước>`: gọi model không thành.",
              "", "## Theo bước", "", "| Bước | Model | Số lần gọi | Giây trung bình | Token vào | Token ra | USD |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    R += [f"| {k} | {', '.join(sorted(b['models']))} | {b['n']} | {b['ms'] / b['n'] / 1000:.1f} | {b['in']} | {b['out']} | "
          f"{b['cost']:.4f} |" for k, b in by_step.items()]
    (OUT / "RESULT.md").write_text("\n".join(R) + "\n", encoding="utf-8")
    print("\n".join(R[4:7]))
    return not missing and ok == n and late == 0


def run_scenario(s):
    inject = {k: json.loads((HERE / v).read_text(encoding="utf-8")) for k, v in s.get("inject", {}).items()}
    log = run(s["name"], (HERE / s["ticket"]).read_text(encoding="utf-8"), inject)
    save(s["name"], log)
    print(f"{s['name']}: {outcome(log)}", flush=True)


def main(a):
    if a[:1] == ["all"] and len(a) == 1:
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(run_scenario, scenarios()))
        return 0 if report() else 1
    if a == ["report"]:
        return 0 if report() else 1
    if a[:1] == ["one"] and len(a) == 2:
        f = Path(a[1])
        name = "one-" + re.sub(r"[^\w-]", "-", f.stem)
        log = run(name, f.read_text(encoding="utf-8"))
        save(name, log)
        print(json.dumps(log[-1], ensure_ascii=False))
        return 0 if log[-1]["status"] in ("done", "no_tests") else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

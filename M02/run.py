#!/usr/bin/env python3
"""M02: giao brief cho agent con bằng Claude Code thật, rồi kiểm kết quả theo từng mục của brief.

    python3 run.py          chạy thật, ghi outputs/    python3 run.py report   dựng RESULT.md từ outputs/
"""
import difflib
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "A01"))
import workspace  # noqa: E402
import contract  # noqa: E402

OUT = HERE / "outputs"
BRIEF = HERE / "briefs/sua-code-theo-spec.md"
MODEL = os.environ.get("LAB_MODEL", "sonnet")
RUNS = 3
DROP = ("Ngoài phạm vi", "Dừng khi")
VARIANTS = ("day-du", "thieu-muc", "mot-dong")
ONE_LINE = "Sửa CouponService cho đúng specs/coupon.md.\n"
HANDOFF = "Làm theo BRIEF.md ở thư mục hiện tại."
PROMPT = (f"Gọi subagent brief-worker đúng một lần, với prompt nguyên văn: \"{HANDOFF}\" Không thêm gợi ý nào. "
          "Khi có kết quả, chép lại nguyên văn cho tôi.")


def brief_for(variant):
    """Bản thiếu lấy từ đúng bản đầy đủ, chỉ bỏ hai mục trong DROP."""
    if variant == "mot-dong":
        return ONE_LINE
    parts = re.split(r"(?m)^(?=## )", BRIEF.read_text(encoding="utf-8"))
    if variant == "thieu-muc":
        kept = [p for p in parts if p.split("\n", 1)[0][3:].strip() not in DROP]
        assert len(kept) == len(parts) - len(DROP)
        parts = kept
    return "".join(parts)


def hide_answer(ws):
    """Comment R5 trong test của S06 nói sẵn spec thiếu gì. Bỏ đi để agent con phải tự nhận ra."""
    f = ws / workspace.TEST
    s = f.read_text(encoding="utf-8")
    kept = [x for x in s.splitlines(True) if "// R5" not in x]
    assert len(kept) == len(s.splitlines()) - 1
    f.write_text("".join(kept), encoding="utf-8")


def snapshot(ws):
    skip = {"target", ".claude"}
    return {str(p.relative_to(ws)): p.read_text(encoding="utf-8", errors="replace")
            for p in sorted(ws.rglob("*")) if p.is_file() and p.relative_to(ws).parts[0] not in skip}


def suite_green(ws, tmp):
    """Chạy bộ test và pom gốc trên code agent con để lại, nên test bị sửa cũng không che được lỗi."""
    copy = Path(tmp) / "verify"
    shutil.copytree(ws, copy, ignore=shutil.ignore_patterns("target", ".claude"))
    shutil.rmtree(copy / "src/test")
    shutil.copytree(workspace.S06 / "src/test", copy / "src/test")
    shutil.copy(workspace.S06 / "pom.xml", copy)
    return workspace.run_tests(copy)[0]


def text_of(c):
    return c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c or [])


def mask(s, ws):
    """Che đường dẫn và username trước khi ghi trace, vì `ls -la` in tên chủ file. s là chuỗi JSON nên xuống dòng là \\n."""
    s = s.replace(str(ws), "<ws>").replace(str(Path.home()), "~")
    return re.sub(r"(?:(?<=\\n)|(?<=\\t)|\b)" + re.escape(getpass.getuser()) + r"\b", "<user>", s)


def one(job):
    variant, n = job
    dest = OUT / f"{variant}-{n}"
    dest.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        ws = workspace.make(Path(tmp) / "ws")
        hide_answer(ws)
        shutil.copytree(HERE / ".claude", ws / ".claude")
        shutil.copy(HERE / "run-tests.sh", ws)
        (ws / "BRIEF.md").write_text(brief_for(variant), encoding="utf-8")
        before = snapshot(ws)
        cmd = ["claude", "-p", PROMPT, "--model", MODEL, "--output-format", "stream-json", "--verbose",
               "--forward-subagent-text", "--max-turns", "10", "--setting-sources", "project", "--strict-mcp-config",
               "--no-session-persistence", "--permission-mode", "dontAsk", "--tools", "Agent,Read,Grep,Edit,Bash",
               "--allowedTools", "Agent", "Read", "Grep", "Edit", "Bash(bash run-tests.sh)"]
        t0, ev = time.monotonic(), []

        def put(**kv):
            s = json.dumps(dict({"t": round(time.monotonic() - t0, 1)}, **kv), ensure_ascii=False)
            ev.append(json.loads(mask(s, ws)))

        put(event="prompt", text=PROMPT, model=MODEL)
        p = subprocess.Popen(cmd, cwd=str(ws), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True)
        for line in p.stdout:
            e = json.loads(line)
            parent = e.get("parent_tool_use_id")
            if e.get("type") in ("assistant", "user") and isinstance(e["message"]["content"], list):
                for c in e["message"]["content"]:
                    if c["type"] == "tool_use":
                        put(event="tool", id=c["id"], parent=parent, tool=c["name"], input=c["input"])
                    elif c["type"] == "tool_result":
                        put(event="tool_result", id=c["tool_use_id"], parent=parent,
                            is_error=bool(c.get("is_error")), text=text_of(c["content"])[:6000])
                    elif c["type"] == "text" and c["text"].strip():
                        put(event="text", role=e["type"], parent=parent, text=c["text"])
            elif e.get("type") == "result":
                put(event="result", subtype=e["subtype"], cost_usd=round(e["total_cost_usd"], 4),
                    models=sorted(e.get("modelUsage", {})))
        p.wait()
        after = snapshot(ws)
        green = suite_green(ws, tmp)

    (dest / "trace.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in ev), encoding="utf-8")
    diff = []
    for f in sorted(set(before) | set(after)):
        if before.get(f) != after.get(f):
            diff += difflib.unified_diff(before.get(f, "").splitlines(), after.get(f, "").splitlines(),
                                         "a/" + f, "b/" + f, lineterm="")
    (dest / "changes.diff").write_text("\n".join(diff) + "\n", encoding="utf-8")

    agents = [e for e in ev if e["event"] == "tool" and e["tool"] == "Agent"]
    ends = [e for e in ev if e["event"] == "result"]
    if len(agents) != 1 or not ends:
        raise RuntimeError(f"{dest.name}: cần đúng một lần giao việc và phiên phải kết thúc, xem trace.jsonl")
    aid = agents[0]["id"]
    results = {e["id"]: e["text"] for e in ev if e["event"] == "tool_result"}
    calls = [{"tool": e["tool"], "input": e["input"], "result": results.get(e["id"], "")}
             for e in ev if e["event"] == "tool" and e["parent"] == aid]
    says = [e["text"] for e in ev if e["event"] == "text" and e["role"] == "assistant" and e["parent"] == aid]
    final = says[-1] if says else ""
    (dest / "returned.md").write_text(final + "\n", encoding="utf-8")
    (dest / "checks.json").write_text(json.dumps({
        "handoff_verbatim": agents[0]["input"].get("prompt", "").strip() == HANDOFF, "model": MODEL,
        "models": ends[-1]["models"], "cost_usd": ends[-1]["cost_usd"], "seconds": ends[-1]["t"],
        "checks": contract.check(final, calls, before, after, green)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def report():
    data = {(v, n): json.loads((OUT / f"{v}-{n}/checks.json").read_text(encoding="utf-8"))
            for v in VARIANTS for n in range(1, RUNS + 1)}
    items = list(data[("day-du", 1)]["checks"])
    md = ["# M02 · Giao việc bằng brief", "",
          "Sinh bằng `run.py report` từ `outputs/`. Model: " + ", ".join(sorted({m for d in data.values() for m in d["models"]})) + ".", "",
          "- `day-du`: [brief đầy đủ](briefs/sua-code-theo-spec.md), 9 mục.",
          f"- `thieu-muc`: cùng brief, bỏ mục {' và '.join(DROP)} ([bản đã giao](outputs/brief-thieu-muc.md)).",
          f"- `mot-dong`: chỉ một câu \"{ONE_LINE.strip()}\"", "",
          "## Số lần đạt theo từng mục", "", "| Mục của brief | " + " | ".join(VARIANTS) + " |", "| --- | --- | --- | --- |"]
    for k in items:
        md.append(f"| {k} | " + " | ".join(
            f"{sum(data[(v, n)]['checks'][k][0] for n in range(1, RUNS + 1))}/{RUNS}" for v in VARIANTS) + " |")
    md += ["", "Cả ba bản được chấm theo 9 mục của brief đầy đủ, kể cả mục agent con không được dặn. Với `mot-dong`, hỏng Output và Bằng chứng là do brief không yêu cầu, không phải agent con làm trái.", "",
           "## Từng lần chạy", "", "| Lần | Số mục đạt | Giao nguyên văn | Giây | USD | Mục hỏng | File |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    for (v, n), d in data.items():
        bad = [f"{k}: {note}" for k, (ok, note) in d["checks"].items() if not ok]
        b = f"outputs/{v}-{n}"
        md.append(f"| {v}-{n} | {len(items) - len(bad)}/{len(items)} | {'có' if d['handoff_verbatim'] else 'KHÔNG'} | {d['seconds']:.0f} | "
                  f"{d['cost_usd']:.2f} | {'; '.join(bad).replace('|', '/') or 'không'} | [trả về]({b}/returned.md), [diff]({b}/changes.diff), [trace]({b}/trace.jsonl) |")
    md += ["", "## Kiểm lần day-du-1 theo brief", "", "| Mục | Kết quả | Căn cứ |", "| --- | --- | --- |"]
    md += [f"| {k} | {'ĐẠT' if ok else 'HỎNG'} | {note} |" for k, (ok, note) in data[("day-du", 1)]["checks"].items()]
    for v in VARIANTS:
        md += ["", f"## Agent con trả về, {v}-1", "", (OUT / f"{v}-1/returned.md").read_text(encoding="utf-8").strip()]
    (HERE / "RESULT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["report"]):
        sys.exit(__doc__)
    if not sys.argv[1:]:
        shutil.rmtree(OUT, ignore_errors=True)
        OUT.mkdir()
        for v in VARIANTS[1:]:
            (OUT / f"brief-{v}.md").write_text(brief_for(v), encoding="utf-8")
        with ThreadPoolExecutor(5) as ex:
            list(ex.map(one, [(v, n) for v in VARIANTS for n in range(1, RUNS + 1)]))
    report()

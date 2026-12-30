#!/usr/bin/env python3
"""A07: giao việc cho subagent bằng Claude Code thật và ghi lại ai đọc gì, trả về gì, mất bao lâu.

    python3 run.py          chạy thật, ghi logs/       python3 run.py report   dựng RESULT.md từ logs/
"""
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

LOGS = HERE / "logs"
MODEL = os.environ.get("LAB_MODEL", "sonnet")
CASES = {
    "giao-mot-viec": "CI vừa đỏ, log ở ci.log. Giao cho subagent phù hợp tìm nguyên nhân, rồi báo lại cho tôi.",
    "song-song": "Có hai việc không phụ thuộc nhau: tìm nguyên nhân CI đỏ (ci.log) và review file review.diff. "
                 "Giao mỗi việc cho subagent phù hợp, chạy cùng lúc, rồi tổng hợp.",
}
SHAPE = {"ci-log-reader": [r"Nguyên nhân:", r"Bằng chứng:.*\w+\.java:\d+", r"Đề xuất sửa:"],
         "code-reviewer": [r"\| *Mức *\| *Vị trí *\| *Lỗi *\| *Hướng sửa *\|", r"\| *(Cao|Vừa|Thấp) *\|"]}


def text_of(c):
    return c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c or [])


def one(name):
    with tempfile.TemporaryDirectory() as tmp:
        ws = workspace.make(Path(tmp) / "ws")
        shutil.copytree(HERE / ".claude", ws / ".claude")
        if name == "song-song":
            shutil.copy(HERE / "inputs/review.diff", ws)

        def clean(v):
            s = json.dumps(v, ensure_ascii=False)
            for path in (os.path.realpath(ws), str(ws)):
                s = s.replace(path, "<ws>")
            return json.loads(s.replace(str(Path.home()), "~"))

        t0 = time.monotonic()
        p = subprocess.Popen(
            ["claude", "-p", CASES[name], "--model", MODEL, "--output-format", "stream-json", "--verbose",
             "--forward-subagent-text", "--max-turns", "15", "--setting-sources", "project", "--strict-mcp-config",
             "--no-session-persistence", "--permission-mode", "dontAsk", "--tools", "Agent,Read,Grep",
             "--allowedTools", "Agent", "Read", "Grep"],
            cwd=str(ws), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        with open(LOGS / f"{name}.jsonl", "w", encoding="utf-8") as f:
            def put(**kv):
                f.write(json.dumps(dict({"t": round(time.monotonic() - t0, 1)}, **clean(kv)), ensure_ascii=False) + "\n")
            put(event="prompt", text=CASES[name], model=MODEL)
            for line in p.stdout:
                e = json.loads(line)
                parent = e.get("parent_tool_use_id")
                if e.get("type") in ("assistant", "user") and isinstance(e["message"]["content"], list):
                    for c in e["message"]["content"]:
                        if c["type"] == "tool_use":
                            put(event="tool", id=c["id"], parent=parent, tool=c["name"], input=c["input"])
                        elif c["type"] == "tool_result":
                            t = text_of(c["content"])
                            put(event="tool_result", id=c["tool_use_id"], parent=parent, chars=len(t),
                                is_error=bool(c.get("is_error")), text=t if parent is None else t[:200])
                        elif c["type"] == "text" and c["text"].strip():
                            put(event="text", role=e["type"], parent=parent, text=c["text"][:3000])
                elif e.get("type") == "system" and str(e.get("subtype", "")).startswith("task_"):
                    put(event=e["subtype"], id=e.get("tool_use_id"), status=e.get("status"), summary=e.get("summary"))
                elif e.get("type") == "result":
                    put(event="result", subtype=e["subtype"], turns=e["num_turns"], cost_usd=round(e["total_cost_usd"], 4),
                        models=sorted(e.get("modelUsage", {})))
        p.wait()


def report():
    md, good = [], True
    for name in CASES:
        ev = [json.loads(x) for x in (LOGS / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]
        jobs = []
        for a in [e for e in ev if e["event"] == "tool" and e["tool"] == "Agent"]:
            kind = a["input"].get("subagent_type")
            mine = [e for e in ev if e.get("parent") == a["id"]]
            tools = [e["tool"] for e in mine if e["event"] == "tool"]
            says = [e["text"] for e in mine if e["event"] == "text" and e["role"] == "assistant"]
            ends = [e["t"] for e in ev if e["event"] == "task_notification" and e["id"] == a["id"]]
            allowed = re.search(r"^tools: (.*)$", (HERE / f".claude/agents/{kind}.md").read_text(encoding="utf-8"), re.M)
            jobs.append({"kind": kind, "start": a["t"], "end": ends[0] if ends else None, "tools": tools,
                         "read": sum(e["chars"] for e in mine if e["event"] == "tool_result"), "final": says[-1] if says else "",
                         "scoped": set(tools) <= set(allowed.group(1).split(", ")),
                         "shape": bool(says) and all(re.search(p, says[-1]) for p in SHAPE[kind])})
        main_reads = [e for e in ev if e["event"] == "tool" and e["parent"] is None and e["tool"] != "Agent"]
        md += [f"## {name}", "", f"Câu lệnh: {CASES[name]} Log: [{name}.jsonl](logs/{name}.jsonl).", "",
               "| Subagent | Bắt đầu, giây | Xong, giây | Tool đã gọi | Ký tự đã đọc | Ký tự trả về | Chỉ dùng tool đã khai | Đúng mẫu output |",
               "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for j in jobs:
            used = ", ".join(f"{t} {j['tools'].count(t)}" for t in sorted(set(j["tools"])))
            md.append(f"| {j['kind']} | {j['start']} | {j['end']} | {used} | {j['read']} | {len(j['final'])} | "
                      f"{'ĐẠT' if j['scoped'] else 'HỎNG'} | {'ĐẠT' if j['shape'] else 'HỎNG'} |")
        want = ["ci-log-reader"] if name == "giao-mot-viec" else ["ci-log-reader", "code-reviewer"]
        ok = sorted(j["kind"] for j in jobs) == want and all(j["scoped"] and j["shape"] and j["end"] for j in jobs)
        md += ["", f"Agent chính tự đọc file: {len(main_reads)} lần."]
        if name == "song-song" and ok:
            overlap = min(j["end"] for j in jobs) - max(j["start"] for j in jobs)
            wall = max(j["end"] for j in jobs) - min(j["start"] for j in jobs)
            ok = overlap > 0
            md.append(f"Hai subagent chạy chồng nhau {overlap:.1f} giây. Cả hai xong sau {wall:.1f} giây, cộng dồn từng việc là "
                      f"{sum(j['end'] - j['start'] for j in jobs):.1f} giây.")
        md += ["", f"Kết quả: {'ĐẠT' if ok else 'HỎNG'}", ""]
        for j in jobs:
            md += [f"{j['kind']} trả về:", "", *["> " + x for x in j["final"].splitlines()], ""]
        good &= ok
    (HERE / "RESULT.md").write_text("\n".join([
        "# A07 · Giao việc cho subagent", "", f"Sinh bằng `run.py report` từ `logs/`. Agent chính: {ev[0]['model']}.", "",
        *md]), encoding="utf-8")
    print((HERE / "RESULT.md").read_text(encoding="utf-8"))
    return good


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["report"]):
        sys.exit(__doc__)
    if not sys.argv[1:]:
        LOGS.mkdir(exist_ok=True)
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(one, CASES))
    sys.exit(0 if report() else 1)

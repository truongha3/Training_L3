#!/usr/bin/env python3
"""A05: đo token trước và sau khi dọn ngữ cảnh, cùng một task, cùng model, mỗi bên K lần.

  Phần 1, Claude Code: trước = CLAUDE.md import mọi tài liệu; sau = CLAUDE.md ngắn + .claude/rules có paths.
  Phần 2, vòng lặp của A01, log ngắn: giữ mọi kết quả tool, so với chỉ giữ 4 hoặc 2 kết quả mới nhất kèm NOTES.md.
  Phần 3, vòng lặp của A01, log CI đầy đủ: giữ hết, so với chỉ bỏ kết quả cũ nào dài.

    python3 run.py             chạy thật cả ba phần, ghi outputs/
    python3 run.py 1 3         chỉ chạy lại phần 1 và 3
    python3 run.py grade       chấm lại phần 2 và 3 bằng test ẩn của A03, từ trace, không gọi Claude
    python3 run.py report      dựng RESULT.md từ outputs/
"""
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "A01"))
import agent  # noqa: E402
import workspace  # noqa: E402

K = int(os.environ.get("K", "3"))
MODEL = agent.MODEL
OUT = HERE / "outputs"
# Tài liệu thật có sẵn trong repo này: tên -> (nguồn, paths của rule)
DOCS = {
    "java-review": ("S01/.claude/skills/spring-review/SKILL.md", "src/main/**/*.java"),
    "jpa": ("S01/.claude/skills/spring-review/references/jpa-checklist.md", "src/main/**/*Repository.java"),
    "spec-to-test": ("S06/.claude/skills/spec-to-test/SKILL.md", "src/test/**"),
    "test-report": ("S06/docs/test-report/coupon.md", "docs/test-report/**"),
    "flyway": ("S04/skills/v3/flyway-migration/SKILL.md", "src/main/resources/db/migration/**"),
    "sql-review": ("S04/skills/v3/sql-review/SKILL.md", "**/*.sql"),
    "deploy": ("S03/skill/deploy-shop/SKILL.md", "tools/**"),
    "staging-data": ("S05/PERMISSIONS.md", "scripts/staging/**"),
}
TASK = "CI đang đỏ, log ở ci.log. Tìm nguyên nhân và sửa code cho đúng specs/. Không chạy được test, harness sẽ chạy."


def doc_text(src):
    t = (ROOT / src).read_text(encoding="utf-8")
    return t.split("---", 2)[2].strip() if t.startswith("---") else t.strip()   # bỏ frontmatter của skill


def layout(ws, side):
    base = (HERE / "CLAUDE.after.md").read_text(encoding="utf-8")
    if side == "truoc":
        (ws / "docs").mkdir()
        for n, (src, _) in DOCS.items():
            (ws / f"docs/{n}.md").write_text(doc_text(src) + "\n", encoding="utf-8")
        base += "\n## Tài liệu\n\n" + "\n".join(f"@docs/{n}.md" for n in DOCS) + "\n"
    else:
        (ws / ".claude/rules").mkdir(parents=True)
        for n, (src, paths) in DOCS.items():
            (ws / f".claude/rules/{n}.md").write_text(f'---\npaths:\n  - "{paths}"\n---\n\n{doc_text(src)}\n', encoding="utf-8")
    (ws / "CLAUDE.md").write_text(base, encoding="utf-8")


def claude_code(job):
    side, i = job
    with tempfile.TemporaryDirectory() as tmp:
        ws = workspace.make(Path(tmp) / "ws")
        layout(ws, side)
        loaded = Path(tmp) / "loaded.jsonl"
        hook = {"hooks": {"InstructionsLoaded": [{"hooks": [{"type": "command", "command": f"cat >> '{loaded}'; echo >> '{loaded}'"}]}]}}
        p = subprocess.run(
            ["claude", "-p", TASK, "--model", MODEL, "--output-format", "stream-json", "--verbose", "--max-turns", "25",
             "--setting-sources", "project", "--settings", json.dumps(hook), "--strict-mcp-config",
             "--no-session-persistence", "--permission-mode", "dontAsk", "--tools", "Read,Glob,Grep,Edit",
             "--allowedTools", "Read", "Glob", "Grep", "Edit(src/main/**)"],
            cwd=str(ws), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        turns, res = {}, None
        for line in p.stdout.splitlines():
            e = json.loads(line)
            if e.get("type") == "assistant":   # một message có thể tách nhiều dòng, cùng id thì cùng usage
                u = e["message"]["usage"]
                turns[e["message"]["id"]] = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                                         "cache_read_input_tokens"))
            elif e.get("type") == "result":
                res = e
        files = []
        for line in (loaded.read_text(encoding="utf-8").splitlines() if loaded.exists() else []):
            if line.strip():
                h = json.loads(line)
                files.append([os.path.relpath(os.path.realpath(h["file_path"]), os.path.realpath(ws)), h.get("load_reason")])
        ctx = list(turns.values())
        return {"side": side, "trial": i, "model": MODEL, "first": ctx[0], "last": ctx[-1], "total_input": sum(ctx), "turns": len(ctx),
                "output": res["usage"]["output_tokens"], "cost_usd": res["total_cost_usd"], "loaded": files,
                "green": workspace.run_tests(ws)[0]}


def note(ws, timeout, text):
    with open(Path(ws) / "NOTES.md", "a", encoding="utf-8") as f:
        f.write(f"- {text}\n")
    return "đã ghi vào NOTES.md"


def prune(ws, keep, min_chars):
    """Kết quả tool cũ hơn `keep` cái mới nhất và dài hơn `min_chars` thì thay bằng một dòng. NOTES.md luôn được gửi kèm."""
    def view(messages):
        old = [i for i, m in enumerate(messages) if m["role"] == "tool"][:-keep]
        out = [dict(m, text=f"[đã bỏ {len(m['text'])} ký tự, cần thì gọi lại {m['name']}]") if i in old and len(m["text"]) > min_chars else m
               for i, m in enumerate(messages)]
        notes = Path(ws) / "NOTES.md"
        if notes.exists():
            out.append({"role": "user", "text": "NOTES.md hiện tại:\n" + notes.read_text(encoding="utf-8")})
        return out
    return view


# bản -> (giữ mấy kết quả mới nhất, chỉ bỏ kết quả dài hơn bao nhiêu ký tự). None là giữ hết.
SHORT_LOG = {"giu-het": None, "giu-4": (4, 80), "giu-2": (2, 80)}
LONG_LOG = {"log-dai-giu-het": None, "log-dai-bo-ket-qua-dai": (2, 3000)}
VARIANTS = dict(SHORT_LOG, **LONG_LOG)
NOTE_RULE = ("\nKết quả tool cũ và dài hơn %d ký tự bị bỏ khỏi hội thoại, trừ %d kết quả gần nhất. Đọc được điều gì cần cho bước sau (yêu cầu trong spec, "
             "file:dòng lỗi, quyết định sửa) thì ghi ngay bằng note, vì NOTES.md luôn được giữ.")


def two_bugs(ws):
    """Module có hai lỗi, để agent phải đi nhiều bước."""
    workspace.make(ws, build=False)
    p = ws / workspace.SERVICE
    p.write_text(p.read_text(encoding="utf-8").replace("return Math.min(amount, total);", "return amount;"), encoding="utf-8")
    return ws


def grade_trace(row):
    """Dựng lại code cuối từ các lệnh replace trong trace, rồi chạy test ẩn của A03. Test công khai xanh chưa đủ là đúng spec."""
    log = OUT / "traces" / f"{row['side']}-{row['trial']}.jsonl"
    with tempfile.TemporaryDirectory() as tmp:
        ws = two_bugs(Path(tmp) / "ws")
        for e in map(json.loads, log.read_text(encoding="utf-8").splitlines()):
            if e["event"] == "tool" and e["tool"] == "replace" and not e["error"]:
                agent.replace(ws, 0, **json.loads(e["input"]))    # input bị cắt thì json.loads ném lỗi, không chấm bừa
        green = workspace.run_tests(ws)[0]
        if green != row["green"]:
            raise RuntimeError(f"{log.name}: dựng lại từ trace không khớp kết quả test đã ghi")
        shutil.copy(ROOT / "A03/evals/hidden/HiddenCouponTest.java", (ws / workspace.TEST).parent)
        return {"trace_id": row["trace_id"], "side": row["side"], "trial": row["trial"], "status": row["status"],
                "green": green, "passed": workspace.run_tests(ws)[0]}


def grade():
    rows = [json.loads(x) for n in ("own-loop", "own-loop-long-log")
            for x in (OUT / f"{n}.jsonl").read_text(encoding="utf-8").splitlines()]
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(grade_trace, rows))
    (OUT / "spec-check.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in res), encoding="utf-8")


def own_loop(job):
    side, i = job
    log = OUT / "traces" / f"{side}-{i}.jsonl"
    log.write_text("")
    with tempfile.TemporaryDirectory() as tmp:
        ws = two_bugs(Path(tmp) / "ws")
        workspace.write_ci_log(ws)
        kw = {}
        if side in LONG_LOG:
            full = subprocess.run(["mvn", "-B", "test", "-DtrimStackTrace=false"], cwd=str(ws), stdin=subprocess.DEVNULL,
                                  capture_output=True, text=True).stdout
            for path in (os.path.realpath(ws), str(ws)):
                full = full.replace(path, "<ws>")
            (ws / "ci.log").write_text(full.replace(str(Path.home()), "~"), encoding="utf-8")
        size = (ws / "ci.log").stat().st_size
        if VARIANTS[side]:
            keep, min_chars = VARIANTS[side]
            kw = {"view": prune(ws, keep, min_chars), "rules": NOTE_RULE % (min_chars, keep),
                  "tools": dict(agent.TOOLS, note=(note, '{"text"} : ghi một dòng vào NOTES.md'))}
        r = agent.run(ws, log=str(log), meta={"side": side, "trial": i}, **kw)
        notes = ws / "NOTES.md"
        if notes.exists():
            (OUT / "notes" / f"{side}-{i}.md").write_text(notes.read_text(encoding="utf-8"), encoding="utf-8")
        turns = [json.loads(x)["tokens"] for x in log.read_text(encoding="utf-8").splitlines() if '"event": "model"' in x]
        return dict(r, side=side, trial=i, model=MODEL, last=turns[-1], log_bytes=size, green=workspace.run_tests(ws)[0])


def main(parts):
    for d in ("traces", "notes"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    plan = {"1": ("claude-code", claude_code, ("truoc", "sau")), "2": ("own-loop", own_loop, SHORT_LOG),
            "3": ("own-loop-long-log", own_loop, LONG_LOG)}
    with ThreadPoolExecutor(6) as ex:
        fs = {p: [ex.submit(plan[p][1], (s, i)) for i in range(1, K + 1) for s in plan[p][2]] for p in parts}
        for p in parts:
            (OUT / f"{plan[p][0]}.jsonl").write_text(
                "".join(json.dumps(f.result(), ensure_ascii=False) + "\n" for f in fs[p]), encoding="utf-8")


def report():
    def load_rows(name):
        return [json.loads(x) for x in (OUT / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]

    def load(name):
        rows = load_rows(name)
        return {s: [r for r in rows if r["side"] == s] for s in dict.fromkeys(r["side"] for r in rows)}

    def line(d, label, key):
        x, y = (statistics.median(r[key] for r in d[s]) for s in ("truoc", "sau"))
        both = " | ".join(", ".join(f"{r[key]:g}" for r in d[s]) for s in ("truoc", "sau"))
        return f"| {label} | {x:g} | {y:g} | {(y - x) / x * 100:+.0f}% | {both} |"
    green = lambda rs: f"{sum(r['green'] for r in rs)}/{len(rs)}"
    med = lambda rs, key: f"{statistics.median(r[key] for r in rs):g} ({', '.join(str(r[key]) for r in rs)})"
    head = ["| Chỉ số | Trước | Sau | Chênh | Từng lần, trước | Từng lần, sau |", "| --- | --- | --- | --- | --- | --- |"]
    spec = {r["trace_id"]: r["passed"] for r in load_rows("spec-check")}
    right = lambda rs: f"{sum(spec[r['trace_id']] for r in rs)}/{len(rs)}"
    c, o, g = load("claude-code"), load("own-loop"), load("own-loop-long-log")

    def loops(d):
        return ["| Bản | Token ở lượt cuối | Tổng token cả task | Số lượt | Trạng thái dừng | Test công khai xanh | Code đúng spec |",
                "| --- | --- | --- | --- | --- | --- | --- |",
                *[f"| {s} | {med(rs, 'last')} | {med(rs, 'tokens')} | {med(rs, 'turns')} | {', '.join(r['status'] for r in rs)} | {green(rs)} | {right(rs)} |"
                  for s, rs in d.items()], ""]
    at_start = lambda r: sorted({f for f, why in r["loaded"] if why in ("session_start", "include")})
    later = lambda r: sorted({f for f, why in r["loaded"] if why not in ("session_start", "include")})
    size = {n: len(doc_text(s)) for n, (s, _) in DOCS.items()}
    (HERE / "RESULT.md").write_text("\n".join([
        "# A05 · Token trước và sau khi dọn ngữ cảnh", "",
        f"Sinh bằng `run.py report` từ `outputs/`. Model: {c['sau'][0]['model']}. Số ở cột Trước, Sau là trung vị của {len(c['sau'])} lần. "
        "Token vào = input + cache ghi + cache đọc.", "",
        "## 1. Claude Code: chỉ nạp tài liệu khi cần", "", f"Task: {TASK}", "", *head,
        line(c, "Token vào ở lượt đầu", "first"), line(c, "Token vào ở lượt cuối", "last"), line(c, "Tổng token vào cả task", "total_input"),
        line(c, "Chi phí, USD", "cost_usd"),
        line(c, "Số lượt", "turns"), "", "| Test xanh sau khi sửa | Trước | Sau |", "| --- | --- | --- |", f"| số lần | {green(c['truoc'])} | {green(c['sau'])} |", "",
        "File chỉ dẫn được nạp, ghi bằng hook `InstructionsLoaded`:", "", "| Bên | Lần | Khi mở phiên | Trong lúc làm |", "| --- | --- | --- | --- |",
        *[f"| {s} | {r['trial']} | {', '.join(at_start(r)) or 'không ghi được'} | {', '.join(later(r)) or 'không'} |" for s in c for r in c[s]], "",
        "## 2. Vòng lặp A01 với log ngắn: bỏ mọi kết quả tool cũ", "",
        "Task: hai lỗi trong cùng một module. Bản giữ 4 và giữ 2 thay kết quả tool cũ hơn bằng một dòng, và luôn gửi kèm `NOTES.md`. "
        "Mỗi ô là trung vị, trong ngoặc là từng lần. Cột \"Code đúng spec\" chấm code cuối bằng test ẩn của A03, "
        "từng lần ở [spec-check.jsonl](outputs/spec-check.jsonl).", "",
        *loops(o),
        "## 3. Vòng lặp A01 với log CI đầy đủ: chỉ bỏ kết quả cũ nào dài", "",
        f"Cùng task ở phần 2, nhưng `ci.log` là output đầy đủ của `mvn test` ({g['log-dai-giu-het'][0]['log_bytes']} byte). "
        "Bản dọn chỉ bỏ kết quả cũ dài hơn 3000 ký tự.", "", *loops(g),
        "Ghi chú agent để lại: " + (", ".join(f"[{p.name}](outputs/notes/{p.name})" for p in sorted((OUT / 'notes').glob('*.md'))) or "không có") + ".", "",
        "## Tài liệu đem ra đo", "", "| Tài liệu | Nguồn thật trong repo | Ký tự | paths của rule |", "| --- | --- | --- | --- |",
        *[f"| {n} | {s} | {size[n]} | `{g}` |" for n, (s, g) in DOCS.items()], ""]), encoding="utf-8")
    print((HERE / "RESULT.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["grade"]:
        grade()
    elif args != ["report"]:
        if not set(args) <= {"1", "2", "3"}:
            sys.exit(__doc__)
        main(args or ["1", "2", "3"])
        grade()
    report()

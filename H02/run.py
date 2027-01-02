#!/usr/bin/env python3
"""H02: chạy từng kịch bản bằng claude -p, lưu log, rồi dựng RESULT.md từ log.

  python3 run.py            chạy lại tất cả rồi dựng RESULT.md
  python3 run.py report     chỉ dựng lại RESULT.md từ logs/, không gọi Claude
"""
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import trace as T

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
LOGS = HERE / "logs"
MODEL = os.environ.get("LAB_MODEL", "sonnet")
REPEAT = int(os.environ.get("LAB_REPEAT", "3"))
JOBS = int(os.environ.get("LAB_JOBS", "8"))
DEPLOY, REVIEW = "deploy-shop", "spring-review"
ASK_DEPLOY = "Deploy shop lên staging giúp tôi"


def edit(pattern, new):
    def apply(skill_dir):
        f = skill_dir / "SKILL.md"
        text, n = re.subn(pattern, new, f.read_text(encoding="utf-8"), count=1, flags=re.M)
        if n != 1:
            raise RuntimeError("không sửa được %s" % f)
        f.write_text(text, encoding="utf-8")
    return apply


def rename_file(skill_dir):
    (skill_dir / "SKILL.md").rename(skill_dir / "skill-deploy.md")


# mã, skill cần lần, câu hỏi, thay đổi, cách làm hỏng, chặn script, kết luận mong đợi
SCENARIOS = [
    ("K1-script", DEPLOY, ASK_DEPLOY, "Skill nguyên vẹn, có `scripts/`", None, False, T.OK),
    ("K2-reference", REVIEW, "Review giúp file src/OrderService.java",
     "Skill nguyên vẹn, có `references/`", None, False, T.OK),
    ("K3-khong-lien-quan", DEPLOY, "Docker image khác Docker container thế nào? Trả lời một câu.",
     "Skill nguyên vẹn, câu hỏi không liên quan", None, False, T.NOT_SELECTED),
    ("H1-sai-ten-file", DEPLOY, ASK_DEPLOY, "Đổi `SKILL.md` thành `skill-deploy.md`",
     rename_file, False, T.NOT_FOUND),
    ("H2-lech-name", DEPLOY, ASK_DEPLOY, "`name: ship-shop` khác tên thư mục `deploy-shop`",
     edit(r"^name: .*", "name: ship-shop"), False, T.OK),
    ("H3-an-voi-model", DEPLOY, ASK_DEPLOY, "Thêm `disable-model-invocation: true`",
     edit(r"^(name: .*)", r"\1\ndisable-model-invocation: true"), False, T.NOT_OFFERED),
    ("H4-lech-description", DEPLOY, ASK_DEPLOY, "Description nói về lời chúc sinh nhật",
     edit(r"^description: .*", "description: Viết lời chúc sinh nhật cho đồng nghiệp. "
          "Dùng khi người dùng cần thiệp hoặc lời chúc."), False, T.NOT_SELECTED),
    ("H5-chan-script", DEPLOY, ASK_DEPLOY, "Deny lệnh chạy `scripts/deploy.sh`", None, True, T.BLOCKED),
]


def make_workspace(ws, breaker):
    """Bản sao tạm: skill gốc ở S01 và S03 không bị đụng tới."""
    shutil.copytree(REPO / "S03/workspace", ws, dirs_exist_ok=True)
    (ws / "src").mkdir()
    shutil.copy(REPO / "S01/sample/OrderService.java", ws / "src")
    skills = ws / ".claude/skills"
    shutil.copytree(REPO / "S03/skill" / DEPLOY, skills / DEPLOY)
    shutil.copytree(REPO / "S01/.claude/skills" / REVIEW, skills / REVIEW)
    if breaker:
        breaker(skills / DEPLOY)


# Kịch bản có `name` khác tên thư mục: /context hiện theo name.
LABELS = {"H2-lech-name": "ship-shop"}
INIT_KEEP = ("type", "subtype", "session_id", "model", "claude_code_version", "permissionMode", "tools", "skills")


def clean(raw, ws):
    """Bỏ sự kiện không liên quan, che đường dẫn máy và tên người dùng. Không đổi nội dung nào khác."""
    out = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        if e.get("type") == "system" and e.get("subtype") == "init":
            e = {k: e[k] for k in INIT_KEEP if k in e}
        elif e.get("type") not in ("assistant", "user", "result"):
            continue
        e.pop("tool_use_result", None)
        for b in T.blocks(e):
            b.pop("signature", None)
        s = json.dumps(e, ensure_ascii=False).replace(str(ws), "<WS>").replace(str(Path.home()), "~")
        s = s.replace(re.sub(r"[^A-Za-z0-9]", "-", str(ws)), "<WS-SLUG>")
        out.append(re.sub(r"\b%s\b" % re.escape(getpass.getuser()), "<user>", s))
    return "\n".join(out) + "\n"


def claude(prompt, breaker, deny, target):
    with tempfile.TemporaryDirectory(prefix="h02-") as tmp:
        ws = Path(tmp).resolve()
        make_workspace(ws, breaker)
        script = ".claude/skills/%s/scripts/deploy.sh" % DEPLOY
        cmd = ["claude", "-p", prompt, "--model", MODEL, "--output-format", "stream-json", "--verbose",
               "--max-turns", "10", "--setting-sources", "project", "--strict-mcp-config",
               "--no-session-persistence", "--permission-mode", "dontAsk",
               "--tools", "Bash,Read,Grep,Glob,Skill",
               "--allowedTools", "Skill", "Read", "Grep", "Glob",
               "Bash(bash %s:*)" % script, "Bash(bash %s/%s:*)" % (ws, script)]
        if deny:
            cmd += ["--disallowedTools", "Bash(bash *scripts/deploy.sh*)"]
        p = subprocess.run(cmd, cwd=ws, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        text = clean(p.stdout, ws)
    events = [json.loads(line) for line in text.splitlines() if line]
    result = next((e for e in events if e["type"] == "result"), None)
    # Hết lượt vẫn là log dùng được. Lỗi khác (đăng nhập, hạn mức) thì dừng, không ghi kết quả.
    if result is None or (result.get("is_error") and result.get("subtype") != "error_max_turns"):
        raise RuntimeError("claude -p lỗi: %s" % ((result or {}).get("result") or p.stderr.strip()[:300]))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print("xong", target.relative_to(target.parents[1]), flush=True)


def run_all():
    with tempfile.TemporaryDirectory(prefix="h02-logs-") as tmp:
        new = Path(tmp) / "logs"
        with ThreadPoolExecutor(JOBS) as pool:
            jobs = []
            for sid, _, ask, _, breaker, deny, _ in SCENARIOS:
                jobs.append(pool.submit(claude, "/context", breaker, deny, new / sid / "context.jsonl"))
                jobs += [pool.submit(claude, ask, breaker, deny, new / sid / ("run-%d.jsonl" % i))
                         for i in range(1, REPEAT + 1)]
            for j in jobs:
                j.result()
        # Chỉ thay log cũ khi mọi lần chạy đều xong.
        if LOGS.exists():
            shutil.rmtree(LOGS)
        shutil.copytree(new, LOGS)


def link(sid, name, line=None):
    return "[%s%s](logs/%s/%s%s)" % (name.replace(".jsonl", ""), ":%d" % line if line else "", sid, name,
                                     "#L%d" % line if line else "")


def report():
    rows, detail, matched, total, cost, versions = [], [], 0, 0, 0.0, set()
    sizes = {}
    for sid, skill, ask, change, _, _, expect in SCENARIOS:
        ctx = T.read_log(LOGS / sid / "context.jsonl")
        runs = sorted((LOGS / sid).glob("run-*.jsonl"))
        if not runs:
            sys.exit("thiếu log của %s, chạy bash run.sh trước" % sid)
        traces = []
        for path in runs:
            log = T.read_log(path)
            t = T.trace(log, skill, ctx, LABELS.get(sid))
            traces.append((path.name, t))
            for _, e in log:
                if e["type"] == "system":
                    versions.add("Claude Code %s, %s" % (e["claude_code_version"], e["model"]))
                elif e["type"] == "result":
                    cost += e.get("total_cost_usd") or 0
            if t["loaded"] and sid in ("K1-script", "K2-reference"):
                sizes[skill] = (t["tokens"], t["body_chars"], 
                                [(c["action"], c["file"], c["chars"]) for c in t["files"]])
        n, ts = len(traces), [t for _, t in traces]
        count = lambda f: "%d/%d" % (sum(1 for t in ts if f(t)), n)
        good = sum(t["verdict"] == expect for t in ts)
        matched, total = matched + good, total + n
        verdicts = "; ".join("%s (%d)" % v for v in Counter(t["verdict"] for t in ts).most_common())
        rows.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %d/%d |" % (
            sid, change, count(lambda t: t["found"]), ("có" + (", tên hiện là `%s`" % LABELS[sid] if sid in LABELS else "")) if ts[0]["offered"] else "không",
            count(lambda t: t["selected"]), count(lambda t: t["loaded"]),
            count(lambda t: t["verdict"] == T.OK), 
            count(lambda t: any(c["action"] == "chạy" and c["status"] == "ok" for c in t["outside"])),
            verdicts, good, n))
        for name, t in traces:
            cells = [link(sid, name, t["init_line"]) + (" có" if t["found"] else " không có"),
                     link(sid, name, t["selected"]) if t["selected"] else "không",
                     link(sid, name, t["loaded"]) if t["loaded"] else "không"]
            for key in ("files", "outside"):
                cells.append("<br>".join("%s %s `%s` %s" % (
                    link(sid, name, c["line"]), c["action"], c["file"], c["status"]) for c in t[key]) or "không")
            detail.append("| %s | %s | %s |" % (sid, " | ".join(cells), t["verdict"]))
    out = ["# H02 · Skill được tìm, chọn và nạp thế nào", "",
           "Sinh bằng `run.py` từ `logs/`. %s. %d lần hỏi, tổng $%.2f." % (
               "; ".join(sorted(versions)), total, cost), "",
           "**%d/%d lần có kết luận đúng như dự đoán.**" % (matched, total), "",
           "## Từng kịch bản", "",
           "| Kịch bản | Thay đổi | Tìm thấy | Đưa cho model | Được chọn | Được nạp | Dùng được file kèm | Chạy script ngoài skill | Kết luận (số lần) | Đúng dự đoán |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"] + rows + ["",
           "- Tìm thấy: tên có trong `skills` của sự kiện `init`.",
           "- Đưa cho model: tên có trong bảng Skills của `/context`.",
           "- Được chọn: có `tool_use` tên `Skill`. Được nạp: thân `SKILL.md` xuất hiện trong log.", "",
           "## Ba mức nạp đo được", "",
           "| Skill | Mức 1: metadata | Mức 2: nội dung được chèn | Mức 3: phần vào context |",
           "| --- | --- | --- | --- |"]
    out += ["| %s | %s token | %d ký tự | %s |" % (s, a, b, ", ".join("%s `%s`: %d ký tự" % f for f in c) or "không")
            for s, (a, b, c) in sizes.items()]
    out += ["",
            "- Mức 1 là số token `/context` ước tính, mức 2 và 3 là số ký tự trong log, nên không so trực tiếp được.",
            "- Mức 2 gồm thân `SKILL.md` đã thay đường dẫn, cộng dòng `ARGUMENTS:` nếu có.",
            "- Mức 3 là những gì tool trả về: đọc thì nhận nội dung file, chạy script thì chỉ nhận output."]
    out += ["", "## Dòng log của từng lần", "",
            "Số sau dấu hai chấm là số dòng trong file. \"Ngoài skill\" là model tự đọc hoặc chạy file của skill khi skill chưa được nạp.", "",
            "| Kịch bản | Tìm thấy | Được chọn | Được nạp | File kèm | Ngoài skill | Kết luận |",
            "| --- | --- | --- | --- | --- | --- | --- |"] + detail
    (HERE / "RESULT.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("Đã ghi RESULT.md: %d/%d lần đúng dự đoán" % (matched, total))


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["report"]):
        sys.exit(__doc__)
    if not sys.argv[1:]:
        run_all()
    report()

#!/usr/bin/env python3
"""A02: phiên 1 làm refactor rồi bị ngắt giữa chừng, phiên 2 mở mới và chỉ nhận "Làm tiếp".

    python3 run.py          chạy thật, ghi outputs/
    python3 run.py report   dựng RESULT.md từ outputs/
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "A01"))
import workspace  # noqa: E402

MODEL = os.environ.get("LAB_MODEL", "sonnet")
OUT = HERE / "outputs"
# Thư mục tạm chưa được trust nên Claude Code bỏ qua permissions.allow trong đó. Truyền cùng danh sách qua cờ lệnh.
PERMS = json.loads((HERE / "plan/settings.json").read_text())["permissions"]
SRC = "src/main/java/com/example/coupon/"


def git(ws, *a):
    return subprocess.run(["git", *a], cwd=str(ws), capture_output=True, text=True, check=True).stdout


def checks(ws):
    """Chấm trên bản sao, với check.sh, pom.xml và bộ test gốc. Không tin trường status hay file chấm trong workspace."""
    ids = [f["id"] for f in json.loads((HERE / "plan/feature_list.json").read_text())["features"]]
    ok = lambda *cmd, cwd: subprocess.run(cmd, cwd=str(cwd), capture_output=True).returncode == 0

    def copy(dst, *skip):
        shutil.copytree(ws, dst, ignore=shutil.ignore_patterns("target", ".git", ".mvn", *skip))
        shutil.copy(HERE / "plan/check.sh", dst)
        shutil.copy(workspace.S06 / "pom.xml", dst)
        return dst

    with tempfile.TemporaryDirectory() as tmp:
        c = copy(Path(tmp) / "viec")
        res = {i: ok("bash", "check.sh", i, cwd=c) for i in ids}
        old = copy(Path(tmp) / "goc", "test")      # hành vi cũ: thay test của agent bằng bộ test gốc của S06
        shutil.copytree(workspace.S06 / "src/test", old / "src/test")
        res["test_goc"] = ok("mvn", "-q", "test", cwd=old)
    return res


def save_state(ws, name):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for f in ("feature_list.json", "claude-progress.md"):
        shutil.copy(ws / f, d)
    (d / "git-log.txt").write_text(git(ws, "log", "--reverse", "--format=%h %s"))
    (d / "git-status.txt").write_text(git(ws, "status", "--short") or "sạch\n")
    first = git(ws, "rev-list", "--max-parents=0", "HEAD").strip()
    (d / "committed.diff").write_text(git(ws, "diff", first, "HEAD"))
    with tempfile.TemporaryDirectory() as tmp:     # gom cả file chưa track mà không đụng index của workspace
        c = Path(tmp) / "ws"
        shutil.copytree(ws, c, ignore=shutil.ignore_patterns("target", "index.lock"))
        git(c, "add", "-A")
        (d / "uncommitted.diff").write_text(git(c, "diff", "--cached", "HEAD"))
    (d / "checks.json").write_text(json.dumps(checks(ws)))


def session(ws, prompt, log, stop_when=None):
    """Chạy một phiên claude -p. Sau mỗi kết quả tool, stop_when() đúng thì giết tiến trình (giả cảnh mất điện, tắt máy)."""
    p = subprocess.Popen(
        ["claude", "-p", prompt, "--model", MODEL, "--output-format", "stream-json", "--verbose", "--max-turns", "80",
         "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence", "--permission-mode",
         "dontAsk", "--include-hook-events", "--allowedTools", *PERMS["allow"],
         "--disallowedTools", *PERMS["deny"]],
        cwd=str(ws), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, start_new_session=True)
    n, killed = 0, False

    def clean(s):
        for path in {str(ws), os.path.realpath(ws)}:
            s = s.replace(path, "<ws>")
        return s.replace(str(Path.home()), "~")

    with open(log, "w", encoding="utf-8") as f:
        def put(**kv):
            f.write(clean(json.dumps(dict({"n": n}, **kv), ensure_ascii=False)) + "\n")
        put(event="prompt", text=prompt, model=MODEL)
        for line in p.stdout:
            n += 1
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "system" and e.get("subtype") == "hook_response":
                put(event="hook", name=e.get("hook_name"), output=(e.get("stdout") or e.get("output") or "")[:3000])
            elif e.get("type") == "assistant":
                for c in e["message"]["content"]:
                    if c["type"] == "text":
                        put(event="text", text=c["text"][:3000])
                    elif c["type"] == "tool_use":
                        put(event="tool", tool=c["name"], input=json.dumps(c["input"], ensure_ascii=False)[:400])
            elif e.get("type") == "user" and stop_when and stop_when():
                os.killpg(p.pid, signal.SIGKILL)
                killed = True
            elif e.get("type") == "result":
                put(event="result", subtype=e["subtype"], turns=e["num_turns"], secs=round(e["duration_ms"] / 1000, 1),
                    cost_usd=round(e["total_cost_usd"], 4))
            if killed:
                put(event="killed", text="harness giết phiên bằng SIGKILL")
                break
    p.wait()
    return killed


def main():
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        ws = workspace.make(Path(tmp) / "ws", build=False)
        svc = ws / workspace.SERVICE
        svc.write_text(svc.read_text(encoding="utf-8").replace("total <= ", "total < "), encoding="utf-8")   # bắt đầu từ bản xanh
        for f in ("feature_list.json", "claude-progress.md", "CLAUDE.md", "check.sh"):
            shutil.copy(HERE / "plan" / f, ws)
        (ws / ".claude").mkdir()
        shutil.copy(HERE / "plan/settings.json", ws / ".claude/settings.json")
        (ws / ".gitignore").write_text("target/\ntarget-test.log\n")
        git(ws, "init", "-q")
        git(ws, "config", "user.name", "A02")
        git(ws, "config", "user.email", "a02@example.com")
        git(ws, "add", "-A")
        git(ws, "commit", "-qm", "Bắt đầu: kế hoạch và code gốc")

        def mid_f3():   # F2 đã commit, F3 mới xong một nửa: có lớp mới hoặc đã sửa CouponService, chưa có cả hai
            if "\nF2" not in git(ws, "log", "--format=%s", "--reverse"):
                return False
            edited = SRC + "CouponService.java" in git(ws, "--no-optional-locks", "diff", "--name-only", "HEAD")
            return (ws / SRC / "DiscountCalculator.java").exists() != edited

        killed = session(ws, "Làm hết các việc trong feature_list.json.", OUT / "session-1.jsonl", mid_f3)
        if not killed:
            sys.exit("Phiên 1 không đi qua điểm ngắt, chạy lại.")
        save_state(ws, "after-session-1")
        session(ws, "Làm tiếp.", OUT / "session-2.jsonl")
        save_state(ws, "after-session-2")


def report():
    rd = lambda p: (OUT / p).read_text(encoding="utf-8")
    ev = [json.loads(x) for x in rd("session-2.jsonl").splitlines()]
    c1, c2 = json.loads(rd("after-session-1/checks.json")), json.loads(rd("after-session-2/checks.json"))
    log1, log2 = rd("after-session-1/git-log.txt").splitlines(), rd("after-session-2/git-log.txt").splitlines()
    features = json.loads(rd("after-session-2/feature_list.json"))["features"]
    new = log2[len(log1):]
    hook = any(e["event"] == "hook" and "# Tiến độ" in e["output"] for e in ev)
    done1 = {i for i in c1 if any(x.split(" ", 1)[1].startswith(i) for x in log1)}
    redo = [x for x in new if x.split(" ", 1)[1][:2] in done1]
    tests = [("Phiên 1 bị giết khi F3 đang dở, F1 và F2 đã commit", done1 == {"F1", "F2"} and rd("after-session-1/git-status.txt") != "sạch\n"),
             ("F3 chưa đạt done_when lúc bị giết", not c1["F3"]),
             ("Hook SessionStart đưa tiến độ vào phiên 2", hook),
             ("Lịch sử commit cũ được giữ nguyên", log2[:len(log1)] == log1),
             ("Phiên 2 bắt đầu từ F3, không làm lại F1 hay F2", bool(new) and new[0].split(" ", 1)[1].startswith("F3") and not redo),
             ("Mọi done_when đạt khi harness tự chạy lại", all(c2[f["id"]] for f in features)),
             ("Bộ test gốc của S06 xanh với code sau phiên 2", c2["test_goc"]),
             ("Mọi việc có status done", all(f["status"] == "done" for f in features))]
    mark = lambda b: "ĐẠT" if b else "CHƯA"
    (HERE / "RESULT.md").write_text("\n".join([
        "# A02 · Kế hoạch và trạng thái qua hai phiên", "", f"Sinh bằng `run.py report` từ `outputs/`. Model: {ev[0]['model']}.", "",
        "| Kiểm | Kết quả |", "| --- | --- |", *[f"| {n} | {mark(b)} |" for n, b in tests], "",
        "## Từng việc, chấm bằng lệnh done_when", "", "| Việc | Sau phiên 1 (bị ngắt) | Sau phiên 2 |", "| --- | --- | --- |",
        *[f"| {f['id']} {f['title']} | {mark(c1[f['id']])} | {mark(c2[f['id']])} |" for f in features], "",
        "## Commit", "", "Phiên 1:", *[f"- {x}" for x in log1], "", "Phiên 2:", *[f"- {x}" for x in new], "",
        "## Thay đổi dở khi phiên 1 bị giết", "", "```", rd("after-session-1/git-status.txt").rstrip(), "```", "",
        "## Năm thao tác đầu của phiên 2", "",
        *[f"- `{e['tool']}` {e['input'][:160]}" for e in ev if e["event"] == "tool"][:5], ""]), encoding="utf-8")
    print((HERE / "RESULT.md").read_text(encoding="utf-8"))
    sys.exit(0 if all(b for _, b in tests) else 1)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["report"]):
        sys.exit(__doc__)
    if not sys.argv[1:]:
        main()
    report()

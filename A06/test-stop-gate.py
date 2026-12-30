#!/usr/bin/env python3
"""Kiểm cổng hoàn thành không cần Claude, dùng `mvn` giả để ép từng tình huống. Test thật chạy trong run.py."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RED, GREEN = "echo '[ERROR] CouponServiceTest.r3 sai'; exit 1", "exit 0"


def project(tmp, mvn, pom=True):
    root = Path(tmp)
    (root / "bin").mkdir()
    if pom:
        (root / "pom.xml").write_text("<project/>")
    set_mvn(root, mvn)
    return root


def set_mvn(root, body):
    f = root / "bin/mvn"
    f.write_text(f"#!/bin/sh\n{body}\n")
    f.chmod(0o755)


def stop(root, session="s1", stdin=None, **env):
    """Chạy đúng lệnh trong settings.json, như Claude Code gọi khi model muốn dừng."""
    conf = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    cmd = conf["hooks"]["Stop"][0]["hooks"][0]["command"].replace("$CLAUDE_PROJECT_DIR/.claude", str(ROOT / ".claude"))
    e = dict(os.environ, PATH=f"{root / 'bin'}:{os.environ['PATH']}", CLAUDE_PROJECT_DIR=str(root), **env)
    data = json.dumps({"session_id": session, "cwd": str(root)}) if stdin is None else stdin
    return subprocess.run(["/bin/sh", "-c", cmd], input=data, capture_output=True, text=True, env=e)


def main():
    res = []

    def case(name, ok):
        res.append(ok)
        print(f"{'OK ' if ok else 'SAI'} | {name}")
    with tempfile.TemporaryDirectory() as t:
        r = stop(project(t, RED))
        case("test đỏ thì chặn, gửi log lỗi cho Claude", r.returncode == 2 and "CouponServiceTest.r3 sai" in r.stderr)
    with tempfile.TemporaryDirectory() as t:
        r = stop(project(t, GREEN))
        case("test xanh thì cho dừng, không nói gì", r.returncode == 0 and not r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as t:
        root = project(t, RED)
        rs = [stop(root) for _ in range(5)]
        case("đỏ mãi: chặn 3 lần, lần 4 cho dừng kèm báo CHƯA XONG, sau đó đếm lại từ đầu",
             [r.returncode for r in rs] == [2, 2, 2, 0, 2] and "CHƯA XONG" in rs[3].stdout)
    with tempfile.TemporaryDirectory() as t:
        root = project(t, RED)
        a = [stop(root).returncode for _ in range(3)]
        case("phiên khác không dùng chung số lần chặn", a == [2, 2, 2] and stop(root, "s2").returncode == 2)
    with tempfile.TemporaryDirectory() as t:
        root = project(t, RED)
        a = [stop(root).returncode for _ in range(2)]
        set_mvn(root, GREEN)
        a.append(stop(root).returncode)
        set_mvn(root, RED)
        a += [stop(root).returncode for _ in range(3)]
        case("xanh một lần thì đếm lại từ đầu", a == [2, 2, 0, 2, 2, 2])
    with tempfile.TemporaryDirectory() as t:
        r = stop(project(t, "sleep 30"), STOP_GATE_TIMEOUT="1")
        case("test treo thì dừng test và chặn", r.returncode == 2 and "quá 1 giây" in r.stderr)
    with tempfile.TemporaryDirectory() as t:
        case("đầu vào hỏng thì chặn", stop(project(t, GREEN), stdin="không phải json").returncode == 2)
    with tempfile.TemporaryDirectory() as t:
        case("máy không có python3 thì chặn", no_python(project(t, GREEN)) == 2)
    with tempfile.TemporaryDirectory() as t:
        case("không có pom.xml thì cho qua", stop(project(t, RED, pom=False)).returncode == 0)
    print(f"TỔNG | cổng hoàn thành | {sum(res)}/{len(res)}")
    return all(res)


def no_python(root):
    conf = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    return subprocess.run(["/bin/sh", "-c", conf["hooks"]["Stop"][0]["hooks"][0]["command"]], input="{}", capture_output=True, text=True,
                          env={"PATH": "/khong-co", "CLAUDE_PROJECT_DIR": str(ROOT)}).returncode


if __name__ == "__main__":
    sys.exit(0 if main() else 1)

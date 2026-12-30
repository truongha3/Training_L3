#!/usr/bin/env python3
"""Dựng thư mục tạm chứa module coupon (S06) đang đỏ CI, để agent làm việc mà không đụng code gốc.

    python3 workspace.py <thư mục mới>     in ra kết quả build; ci.log nằm trong thư mục đó
"""
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path

S06 = Path(__file__).resolve().parent.parent / "S06"
SERVICE = "src/main/java/com/example/coupon/CouponService.java"
TEST = "src/test/java/com/example/coupon/CouponServiceTest.java"


def make(ws, build=True):
    """Chép module về trạng thái có lỗi biên thật của S06 (đơn bằng đúng mức tối thiểu bị từ chối)."""
    ws = Path(ws)
    ws.mkdir(parents=True, exist_ok=True)
    shutil.copy(S06 / "pom.xml", ws)
    for d in ("src", "specs"):
        shutil.copytree(S06 / d, ws / d)
    shutil.copy(S06 / "fixtures/CouponService.java", ws / SERVICE)
    if build:
        write_ci_log(ws)
    return ws


def write_ci_log(ws):
    ok, out = run_tests(ws)
    (Path(ws) / "ci.log").write_text(out + "\n", encoding="utf-8")
    return ok


def run_tests(ws, timeout=120):
    """Chạy mvn test thật. Trả (xanh?, log đã bỏ đường dẫn máy và phần trợ giúp của Maven)."""
    p = subprocess.Popen(["mvn", "-q", "test"], cwd=str(ws), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, start_new_session=True)
    try:
        raw, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)   # mvn sinh tiến trình con, phải dừng cả nhóm
        p.communicate()
        raise
    if p.returncode == 0:
        return True, "BUILD XANH: mọi test đều qua"
    text = raw.decode("utf-8", "replace")
    for path in {str(ws), os.path.realpath(ws)}:
        text = text.replace(path, "<ws>")
    text = text.replace(str(Path.home()), "~")
    keep, seen = [], set()
    for line in text.splitlines():
        s = line.rstrip()
        if re.search(r"Help 1|re-run Maven|Re-run Maven|For more information|dump file|surefire-reports", s):
            continue
        if re.match(r"\s+at (org\.junit|java\.|jdk\.)", s) or s in ("", "[ERROR]", "[ERROR] ") or s in seen:
            continue
        seen.add(s)
        keep.append(s)
    return False, "BUILD ĐỎ\n" + "\n".join(keep[:40])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Dùng: python3 workspace.py <thư mục mới>")
    w = make(sys.argv[1])
    print((w / "ci.log").read_text(encoding="utf-8"))

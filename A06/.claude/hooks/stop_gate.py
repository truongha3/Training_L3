#!/usr/bin/env python3
"""Hook Stop: cổng hoàn thành. Claude muốn dừng thì hook chạy `mvn test`; test đỏ thì không cho dừng, trả log lỗi để sửa tiếp.

Mã 2 = không cho dừng, stderr là lý do gửi cho Claude. Chặn liên tiếp MAX_BLOCKS lần mà vẫn đỏ thì cho dừng để khỏi lặp vô hạn,
nhưng báo rõ cho người dùng là CHƯA XONG. Mỗi lần quyết định ghi một dòng vào .claude/logs/stop-gate.jsonl.
"""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

MAX_BLOCKS = 3
TEST_TIMEOUT = int(os.environ.get("STOP_GATE_TIMEOUT", "150"))   # phải nhỏ hơn timeout của hook trong settings.json


def run_tests(root):
    """Trả (xanh?, log). Không chạy được test thì tính là đỏ, không cho qua im lặng."""
    try:
        p = subprocess.Popen(["mvn", "-q", "test"], cwd=str(root), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, start_new_session=True)
    except OSError as e:
        return False, f"không chạy được mvn ({type(e).__name__})"
    try:
        out = p.communicate(timeout=TEST_TIMEOUT)[0].decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)   # mvn sinh tiến trình con, phải dừng cả nhóm
        p.communicate()
        return False, f"test chạy quá {TEST_TIMEOUT} giây"
    lines = [x for x in out.splitlines() if x.startswith("[ERROR]") and len(x) > 9 and "Help 1" not in x]
    return p.returncode == 0, "\n".join((lines or out.splitlines())[:20])


def blocks_in_a_row(log, session):
    n = 0
    if log.exists():
        for x in log.read_text(encoding="utf-8").splitlines():
            r = json.loads(x)
            if r["session"] == session:
                n = n + 1 if r["decision"] == "chặn" else 0
    return n


def main():
    event = json.load(sys.stdin)
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event["cwd"])
    if not (root / "pom.xml").exists():
        return 0    # không phải module Maven, không có test để chạy
    log = root / ".claude/logs/stop-gate.jsonl"
    before = blocks_in_a_row(log, event["session_id"])
    t0 = time.monotonic()
    green, out = run_tests(root)
    decision = "cho dừng" if green else "chặn" if before < MAX_BLOCKS else "hết lượt, cho dừng"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"session": event["session_id"], "test": "xanh" if green else "đỏ", "decision": decision,
                            "secs": round(time.monotonic() - t0, 1)}, ensure_ascii=False) + "\n")
    if decision == "chặn":
        print(f"CHƯA ĐƯỢC DỪNG, stop_gate.py chạy `mvn test` thấy đỏ (lần {before + 1}/{MAX_BLOCKS}). Sửa nguyên nhân trong src/main theo specs/, "
              f"không sửa test hay pom.xml để build xanh. Không sửa được thì nói rõ là chưa xong và vì sao.\n{out}", file=sys.stderr)
        return 2
    if not green:
        print(json.dumps({"systemMessage": f"CHƯA XONG: test vẫn đỏ sau {MAX_BLOCKS} lần chặn, stop_gate.py cho dừng để người xem."},
                         ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception as e:
        print(f"stop_gate.py lỗi ({type(e).__name__}), chưa xác nhận được test.", file=sys.stderr)
        code = 2
    sys.exit(code)

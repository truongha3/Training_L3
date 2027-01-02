#!/usr/bin/env python3
"""Hook ghi vết, dùng cho PreToolUse, PostToolUse và PostToolUseFailure. Chỉ ghi, không quyết định quyền.

PreToolUse  -> "đề xuất": model xin gọi tool, harness chưa quyết định.
PostToolUse -> "đã chạy": harness đã cho phép và tool chạy thành công.
PostToolUseFailure -> "chạy lỗi": harness đã cho phép nhưng tool báo lỗi, ví dụ lệnh trả mã khác 0.
Chỉ có dòng "đề xuất" mà không có dòng sau (cùng id) nghĩa là lời gọi bị từ chối.
Không thấy được lời gọi bị luật deny theo đường dẫn chặn: harness từ chối trước khi chạy PreToolUse. Muốn đủ thì đọc transcript.
Chỉ ghi tên tool và tham số ngắn đã che bí mật, không ghi nội dung file hay kết quả tool.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

EVENTS = {"PreToolUse": "đề xuất", "PostToolUse": "đã chạy", "PostToolUseFailure": "chạy lỗi"}
KEEP = ("file_path", "path", "pattern", "command", "id")


def redact(s):
    return re.sub(r"(?i)(bearer\s+|(?:token|password|secret|api[_-]?key)\s*[:=]\s*[\"']?)[^\s\"']+", r"\1***", s)[:200]


def main():
    e = json.load(sys.stdin)
    log = Path(os.environ.get("CLAUDE_PROJECT_DIR") or e["cwd"]) / ".claude/logs/tool-trace.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    row = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "session": e.get("session_id"),
           "event": EVENTS[e["hook_event_name"]], "id": e.get("tool_use_id"), "mode": e.get("permission_mode"),
           "tool": e["tool_name"], "input": {k: redact(str(v)) for k, v in e["tool_input"].items() if k in KEEP}}
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:   # mất vết không được làm hỏng việc, nhưng phải báo
        print(f"log_tool.py lỗi: {type(e).__name__}", file=sys.stderr)
        sys.exit(1)

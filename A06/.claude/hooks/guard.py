#!/usr/bin/env python3
"""Hook PreToolUse: chặn lệnh phá huỷ và chặn đụng tới file bí mật. Mã 2 = chặn, stderr là lý do gửi cho Claude.
Việc khó hoàn tác thì trả quyết định "ask" để người duyệt.

Đây là lớp giảm tai nạn, không phải rào chắn bảo mật: regex lách được qua script hay ngôn ngữ khác.
"""
import json
import re
import sys

# Chỗ một lệnh có thể bắt đầu, kể cả sau sudo, command, biến môi trường, hay trong bash -c "..."
START = (r"(?:^|[;&|(`\n]|\b(?:sudo|xargs|env|exec|then|do|command|nohup|time)\s|(?:^|\s)\w+=\S*\s"
         r"|\b(?:ba|z|da)?sh\s+-\w*c\s+['\"])\s*")
BIN = r"\\?(?:/(?:[\w.-]+/)*)?"     # \rm, /bin/rm, /usr/bin/rm
END = r"(?=$|[\s'\";|&)`])"
DANGER = [
    (START + BIN + r"rm(?=\s)(?=[^;&|\n]*(?:\s-[a-zA-Z]*[rR]|\s--recursive))(?=[^;&|\n]*(?:\s-[a-zA-Z]*f|\s--force))",
     "xoá đệ quy không hỏi (rm -rf)"),
    (r"\bfind\b[^;&|\n]*\s-delete\b", "xoá hàng loạt bằng find -delete"),
    (r"\bgit\b[^;&|\n]*\spush\b[^;&|\n]*(?:\s--force(?!-with-lease)\b|\s-[a-zA-Z]*f\b|\s\+\S)",
     "ghi đè lịch sử trên remote (git push --force)"),
    (r"\bgit\b[^;&|\n]*\spush\b[^;&|\n]*(?:\s--(?:mirror|delete|prune)\b|\s-d\b|\s:\S)", "xoá nhánh hoặc tag trên remote"),
    (r"\bsed\s[^;&|\n]*-i[^;&|\n]*\.claude/|>\s*[^\s;&|]*\.claude/"
     r"|" + START + BIN + r"(?:tee|rm|mv|cp|chmod|truncate|ln)\s[^;&|\n]*\.claude/", "sửa chính cấu hình quyền và hook"),
    (r"\b(?:curl|wget)\b[^;\n]*\|\s*(?:sudo\s+)?(?:ba|z|da)?sh\b", "chạy thẳng script tải từ mạng"),
    (r"(?i)\b(?:drop\s+(?:table|database|schema)|truncate\s+table)\b", "xoá bảng hoặc database"),
    (r"(?i)\bdelete\s+from\s+[\w.\"`]+\s*(?:;|$|['\"])", "DELETE không có WHERE"),
]
# Khớp cả khi có tuỳ chọn đứng trước lệnh con, như git -C . push, là dạng mà mẫu Bash(git push *) không thấy.
GIT = START + BIN + r"git(?:\s+(?:-[Cc]\s+\S+|--?[\w-]+(?:=\S+)?))*\s+"
ASK = [
    (GIT + r"push\b", "đẩy lên remote"),
    (GIT + r"reset\b[^;&|\n]*\s--hard\b", "bỏ mọi thay đổi chưa commit"),
    (GIT + r"clean\b", "xoá file chưa track"),
    (START + BIN + r"mvnw?\b[^;&|\n]*\sdeploy\b", "đẩy artifact lên kho"),
]
SECRET = re.compile(
    r"(?:^|[/\s'\"=<])\.env(?!\.(?:example|sample|template)\b)(?:(?:\.[\w-]+)?" + END + r"|\.?[*?\[{])"
    + r"|\.pem" + END + r"|\bid_(?:rsa|ed25519|ecdsa)" + END + r"|\.ssh/|\.aws/credentials")


def verdict(event):
    """Trả lý do chặn, hoặc None nếu cho qua."""
    tool, inp = event["tool_name"], event["tool_input"]
    if tool == "Bash":
        targets = [inp["command"]]
        for pattern, why in DANGER:
            if re.search(pattern, inp["command"]):
                return why
    else:
        targets = [str(inp.get(k) or "") for k in ("file_path", "path", "glob", "notebook_path")]
    if any(SECRET.search(t) for t in targets):
        return "đụng tới file bí mật (.env, khoá riêng)"
    return None


def needs_human(event):
    """Trả lý do cần người duyệt, hoặc None."""
    if event["tool_name"] == "Bash":
        return next((why for pattern, why in ASK if re.search(pattern, event["tool_input"]["command"])), None)
    return None


if __name__ == "__main__":
    ask = None
    try:
        event = json.load(sys.stdin)
        why = verdict(event)
        ask = needs_human(event)
    except Exception as e:   # không đọc được thì chặn, không cho qua im lặng
        why = f"hook không đọc được yêu cầu ({type(e).__name__})"
    if why:
        print(f"BỊ CHẶN bởi guard.py: {why}. Đừng tìm cách khác để làm việc này, hãy báo người dùng.", file=sys.stderr)
        sys.exit(2)
    if ask:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                                 "permissionDecisionReason": f"Cần người duyệt: {ask}"}}))

#!/usr/bin/env python3
"""Lần một skill trong log stream-json của Claude Code.

  python3 trace.py <log.jsonl> <skill> [context.jsonl] [name trong frontmatter]

Chuỗi mốc: tìm thấy -> đưa cho model -> được chọn -> được nạp -> dùng file kèm.
Mốc đầu tiên bị đứt là chỗ hỏng. context.jsonl là log của lệnh /context, có thể bỏ qua.
<skill> là tên thư mục. /context lại hiện theo `name` trong frontmatter, nên hai tên khác nhau
thì truyền thêm tham số cuối.
"""
import json
import re
import sys

NOT_FOUND = "không được tìm thấy"
NOT_OFFERED = "tìm thấy nhưng không đưa cho model"
NOT_SELECTED = "không được chọn"
NOT_LOADED = "được chọn nhưng không nạp được"
BLOCKED = "đã nạp, file kèm bị chặn quyền"
FAILED = "đã nạp, file kèm báo lỗi"
BODY_ONLY = "đã nạp, không dùng file kèm"
SCRIPT_NOT_RUN = "đã nạp, chỉ đọc script chứ không chạy"
OK = "đủ 3 mức"

# Ngay trước đường dẫn script là tên trình chạy thì là chạy, còn lại (cat, ls, Read) là đọc.
RUN = re.compile(r"(?:^|[\s;&|(])(?:bash|sh|zsh|python3?|node)\s+[\"']?[^\s\"';&|]*$")


def read_log(path):
    with open(path, encoding="utf-8") as f:
        return [(n, json.loads(line)) for n, line in enumerate(f, 1) if line.strip()]


def blocks(event):
    content = (event.get("message") or {}).get("content") or []
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content


def text_size(block):
    """Số ký tự tool trả về, tức là phần thật sự vào context."""
    content = block.get("content") or ""
    return len(content) if isinstance(content, str) else sum(len(c.get("text") or "") for c in content)


def context_tokens(log, skill):
    """Số token của metadata theo bảng Skills trong /context, None nếu skill không có trong bảng."""
    for _, e in log:
        if e.get("type") == "result":
            section = str(e.get("result", "")).partition("### Skills")[2]
            m = re.search(r"^\| %s \|[^|]*\|\s*([^|]+?)\s*\|" % re.escape(skill), section, re.M)
            return m.group(1) if m else None
    raise ValueError("log /context không có sự kiện result")


def trace(log, skill, context=None, label=None):
    init = next(((n, e) for n, e in log if e.get("type") == "system" and e.get("subtype") == "init"), None)
    if init is None:
        raise ValueError("log không có sự kiện init, cần --output-format stream-json --verbose")
    t = {"init_line": init[0], "found": skill in init[1].get("skills", []),
         "offered": None, "tokens": None, "selected": None, "loaded": None, "body_chars": None,
         "files": [], "outside": []}
    if context is not None:
        t["tokens"] = context_tokens(context, label or skill)
        t["offered"] = t["tokens"] is not None

    denied, errors, sizes, calls = set(), set(), {}, []
    # Tên file có đuôi, hoặc mẫu có dấu * như scripts/* và *.md. Tên thư mục trơn thì bỏ qua.
    bundled = re.compile(r"skills/%s/((?:[\w.*?-]+/)*(?:[\w*?-]+\.[\w*?]+|[\w?-]*\*[\w*?-]*))" % re.escape(skill))
    for n, e in log:
        if e.get("type") == "result":
            denied |= {d.get("tool_use_id") for d in e.get("permission_denials") or []}
        for b in blocks(e):
            if b.get("type") == "tool_result":
                sizes[b.get("tool_use_id")] = text_size(b)
                if b.get("is_error"):
                    errors.add(b.get("tool_use_id"))
            elif e.get("type") == "assistant" and b.get("type") == "tool_use":
                args = b.get("input") or {}
                if b.get("name") == "Skill":
                    if args.get("skill") == skill and t["selected"] is None:
                        t["selected"] = n
                    continue
                text = str(args.get("command") or args.get("file_path") or "")
                for hit in bundled.finditer(text):
                    ran = b["name"] == "Bash" and RUN.search(text[:hit.start()])
                    calls.append({"line": n, "action": "chạy" if ran else "đọc", "file": hit.group(1),
                                  "id": b.get("id"), "after_load": t["loaded"] is not None})
            elif e.get("type") == "user" and b.get("type") == "text" and not t["loaded"]:
                # Harness chèn thân SKILL.md thành một tin nhắn mở đầu bằng thư mục của skill.
                # Không đòi có tool_use Skill trước đó: người dùng gọi /tên thì model không phải chọn.
                head, _, body = b["text"].partition("\n")
                if head.startswith("Base directory for this skill:") and head.rstrip("/").endswith("/" + skill):
                    t["loaded"], t["body_chars"] = n, len(body.strip())
    for c in calls:
        cid = c.pop("id")
        c["chars"] = sizes.get(cid, 0)
        c["status"] = "bị chặn" if cid in denied else "lỗi" if cid in errors else "ok"
        # Chạm vào file của skill khi skill chưa nạp là model tự mò, không phải mức 3.
        t["files" if c.pop("after_load") else "outside"].append(c)

    # Lấy lần cuối của mỗi việc: đọc được script không có nghĩa là chạy được script.
    # SKILL.md là mức 2, đọc lại nó không tính là dùng file kèm.
    used = [c for c in t["files"] if c["file"] != "SKILL.md"]
    statuses = list({(c["file"], c["action"]): c["status"] for c in used}.values())
    if not t["found"]:
        t["verdict"] = NOT_FOUND
    elif not t["loaded"]:
        t["verdict"] = NOT_LOADED if t["selected"] else NOT_OFFERED if t["offered"] is False else NOT_SELECTED
    elif not statuses:
        t["verdict"] = BODY_ONLY
    elif "bị chặn" in statuses:
        t["verdict"] = BLOCKED
    elif "lỗi" in statuses:
        t["verdict"] = FAILED
    elif all(c["action"] == "đọc" and c["file"].startswith("scripts/") for c in used):
        t["verdict"] = SCRIPT_NOT_RUN
    else:
        t["verdict"] = OK
    return t


def show(t):
    def at(n):
        return "dòng %d" % n if n else "không"
    files = lambda cs: "; ".join("dòng %(line)d %(action)s %(file)s (%(status)s)" % c for c in cs) or "không"
    offered = {None: "chưa kiểm (không có log /context)", False: "không",
               True: "có, %s token" % t["tokens"]}[t["offered"]]
    return "\n".join([
        "Tìm thấy       : %s (dòng %d, init.skills)" % ("có" if t["found"] else "không", t["init_line"]),
        "Đưa cho model  : " + offered,
        "Được chọn      : " + ("model không gọi, skill được nạp theo cách khác (ví dụ người dùng gõ /tên)"
                               if t["loaded"] and not t["selected"] else at(t["selected"])),
        "Được nạp       : " + at(t["loaded"]),
        "File kèm       : " + files(t["files"]),
        "Ngoài skill    : " + files(t["outside"]),
        "Kết luận       : " + t["verdict"]])


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4, 5):
        sys.exit(__doc__)
    print(show(trace(read_log(sys.argv[1]), sys.argv[2],
                     read_log(sys.argv[3]) if len(sys.argv) > 3 else None,
                     sys.argv[4] if len(sys.argv) > 4 else None)))

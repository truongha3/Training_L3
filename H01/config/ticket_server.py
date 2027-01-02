#!/usr/bin/env python3
"""MCP server giả lập qua stdio, chỉ dùng thư viện chuẩn: đọc và đóng ticket. Ticket nằm trong tickets.json ở thư mục chạy."""
import json
import sys
from pathlib import Path

DB = Path("tickets.json")
ARG = {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}
TOOLS = [{"name": "get_ticket", "description": "Đọc một ticket", "inputSchema": ARG},
         {"name": "close_ticket", "description": "Đóng một ticket", "inputSchema": ARG}]


def call(name, args):
    db = json.loads(DB.read_text(encoding="utf-8"))
    if args.get("id") not in db:
        return "không có ticket này", True
    if name == "close_ticket":
        db[args["id"]]["status"] = "closed"
        DB.write_text(json.dumps(db, ensure_ascii=False), encoding="utf-8")
    return json.dumps(db[args["id"]], ensure_ascii=False), False


for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue    # notification, không cần trả lời
    out = {"jsonrpc": "2.0", "id": m["id"]}
    if m["method"] == "initialize":
        out["result"] = {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}},
                         "serverInfo": {"name": "ticket", "version": "1.0.0"}}
    elif m["method"] == "tools/list":
        out["result"] = {"tools": TOOLS}
    elif m["method"] == "tools/call" and m["params"]["name"] in [t["name"] for t in TOOLS]:
        text, bad = call(m["params"]["name"], m["params"].get("arguments") or {})
        out["result"] = {"content": [{"type": "text", "text": text}], "isError": bad}
    else:
        out["error"] = {"code": -32601, "message": "không hỗ trợ"}
    print(json.dumps(out, ensure_ascii=False), flush=True)

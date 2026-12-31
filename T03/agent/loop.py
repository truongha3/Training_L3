#!/usr/bin/env python3
"""Vòng lặp tool use theo Messages API, nối thẳng với MCP server specpilot. Chỉ dùng thư viện chuẩn.

    python3 agent/loop.py           chạy thật với model local (Ollama), ghi logs/agent-local.jsonl và agent/RESULT.md
    python3 agent/loop.py report    chỉ dựng lại RESULT.md từ log

Đổi model: LLM_BASE_URL, LLM_MODEL. Gọi Claude thật: LLM_BASE_URL=https://api.anthropic.com, LLM_MODEL=claude-sonnet-5-6
và ANTHROPIC_API_KEY trong biến môi trường. Key chỉ được gửi tới api.anthropic.com.
"""
import itertools
import json
import os
import queue
import secrets
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG, OUT = ROOT / "logs/agent-local.jsonl", ROOT / "agent/RESULT.md"
CLAUDE = "https://api.anthropic.com"
BASE_URL = os.environ.get("LLM_BASE_URL", "http://localhost:11434").rstrip("/")
MODEL = os.environ.get("LLM_MODEL", "llama3.2")
MAX_TURNS, MAX_TOKENS, TOOL_TIMEOUT, RUNS = 6, 1024, 20, 3
SYSTEM = ("You answer questions about a database. Call the tools to look things up, never guess columns. "
          "When you need several independent lookups, call all of them in the same turn. "
          "If a tool returns an error, read the message, fix the input and call again.")


# ---------- Tool: lấy từ MCP server, đổi sang dạng strict ----------

class ToolFailure(Exception):
    """Tool không chạy được. Nội dung là câu gửi cho model, phải nói cách xử lý tiếp."""


class McpServer:
    """Client MCP tối thiểu qua stdio. Gọi được từ nhiều luồng, trả lời được ghép theo id."""

    def __init__(self):
        env = dict(os.environ, SPECPILOT_DB_TOKEN=secrets.token_hex(24), SPECPILOT_READONLY="true",
                   SPECPILOT_AUDIT_LOG="target/agent-server.log")
        env.pop("ANTHROPIC_API_KEY", None)
        self.proc = subprocess.Popen(["java", "-Dfile.encoding=UTF-8", "-jar", "target/specpilot-mcp.jar"], cwd=ROOT, env=env,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, encoding="utf-8")
        self.ids, self.waiting, self.lock = itertools.count(1), {}, threading.Lock()
        threading.Thread(target=self._read, daemon=True).start()
        self._request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                     "clientInfo": {"name": "agent-loop", "version": "1"}}, 60)
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.proc.stdin.close()
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            self.proc.kill()

    def _read(self):
        for line in self.proc.stdout:
            msg = json.loads(line)
            box = self.waiting.pop(msg.get("id"), None)
            if box:
                box.put(msg)

    def _send(self, msg):
        with self.lock:
            self.proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
            self.proc.stdin.flush()

    def _request(self, method, params, timeout):
        i, box = next(self.ids), queue.Queue()
        self.waiting[i] = box
        self._send({"jsonrpc": "2.0", "id": i, "method": method, "params": params})
        try:
            msg = box.get(timeout=timeout)
        except queue.Empty:
            self.waiting.pop(i, None)
            raise ToolFailure(f"Tool không trả lời sau {timeout} giây. Thử lại một lần, vẫn lỗi thì báo người dùng.")
        if "error" in msg:
            raise ToolFailure(f"Server từ chối lời gọi: {msg['error'].get('message')}. Kiểm lại tên và tham số.")
        return msg["result"]

    def list_tools(self):
        return self._request("tools/list", {}, 30)["tools"]

    def call(self, name, args):
        """Trả (nội dung, is_error)."""
        r = self._request("tools/call", {"name": name, "arguments": args}, TOOL_TIMEOUT)
        return "\n".join(c.get("text", "") for c in r["content"]), bool(r.get("isError"))


FORMATS = {"date-time", "time", "date", "duration", "email", "hostname", "uri", "ipv4", "ipv6", "uuid"}
KEEP = {"type", "properties", "required", "description", "enum", "const", "items", "default", "pattern", "format", "title"}


def strict_schema(schema):
    """Đổi schema của MCP server sang tập con mà strict nhận: bỏ $schema và format lạ (int32, int64), đóng object.

    Từ khoá không giữ được mà có nghĩa (minimum, maxLength...) thì chép vào description, server vẫn là nơi kiểm thật.
    """
    out = {k: v for k, v in schema.items() if k in KEEP and not (k == "format" and v not in FORMATS)}
    lost = {k: v for k, v in schema.items() if k not in KEEP and k not in ("$schema", "additionalProperties")}
    if lost:
        out["description"] = (out.get("description", "") + " Ràng buộc: " + json.dumps(lost, ensure_ascii=False)).strip()
    if schema.get("type") == "object":
        out["properties"] = {k: strict_schema(v) for k, v in schema.get("properties", {}).items()}
        out["additionalProperties"] = False
    if isinstance(schema.get("items"), dict):
        out["items"] = strict_schema(schema["items"])
    return out


def allowed_names():
    """Chỉ đưa cho model tool được allow. Vòng lặp này không có người duyệt nên tool ask và deny đều bị bỏ."""
    rules = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))["permissions"]["allow"]
    return {r.replace("mcp__specpilot__", "") for r in rules}


def claude_tools(mcp_tools, names):
    return [{"name": t["name"], "description": t["description"], "strict": True, "input_schema": strict_schema(t["inputSchema"])}
            for t in mcp_tools if t["name"] in names]


# ---------- Request ----------

def build_request(messages, tools, model=None, tool_choice="auto"):
    """Claude Opus 5.5, Sonnet 5.5 trở lên trả 400 nếu ép gọi tool (any, tool), nên ở đây chỉ có auto và none.

    auto: model tự quyết. none: lượt cuối, bắt buộc trả lời bằng chữ; vẫn gửi tools vì lịch sử có tool_use.
    """
    if tool_choice not in ("auto", "none"):
        raise ValueError(f"tool_choice {tool_choice!r} bị cấm: model không nhận ép gọi tool. Dùng auto và nêu yêu cầu trong prompt.")
    return {"model": model or MODEL, "max_tokens": MAX_TOKENS, "system": SYSTEM, "messages": messages, "tools": tools,
            "tool_choice": {"type": tool_choice}}


def post(body, base_url=None):
    base = (base_url or BASE_URL).rstrip("/")
    key = os.environ.get("ANTHROPIC_API_KEY", "") if base == CLAUDE else "local"
    if not key:
        raise RuntimeError("Thiếu ANTHROPIC_API_KEY")
    req = urllib.request.Request(base + "/v1/messages", json.dumps(body).encode(), {
        "content-type": "application/json", "anthropic-version": "2026-10-21", "x-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")


# ---------- Vòng lặp ----------

def run_tool(block, tools, call):
    """Chạy một tool_use. Luôn trả đúng một tool_result mang id của nó, kể cả khi tool hỏng."""
    names = [t["name"] for t in tools]
    try:
        if block["name"] not in names:
            text, bad = f"Không có tool '{block['name']}'. Chỉ dùng được: {', '.join(names)}.", True
        else:
            text, bad = call(block["name"], block["input"])
    except ToolFailure as e:
        text, bad = str(e), True
    except Exception as e:   # lỗi lạ vẫn phải thành tool_result, thiếu một id là request sau bị 400
        text, bad = f"Tool lỗi ngoài dự kiến ({type(e).__name__}). Đừng gọi lại y hệt, hãy báo người dùng.", True
    return {"type": "tool_result", "tool_use_id": block["id"], "content": text, "is_error": bad}


def run(task, tools, call, send=post, model=None, max_turns=MAX_TURNS, need_tool=True):
    """Trả {status, text, messages}. Lượt cuối dùng tool_choice none để luôn có câu trả lời thay vì dừng giữa chừng."""
    messages = [{"role": "user", "content": task}]
    called = nudged = False

    def end(status, text=""):
        return {"status": status, "text": text, "messages": messages}

    for turn in range(1, max_turns + 1):
        r = send(build_request(messages, tools, model, "none" if turn == max_turns else "auto"))
        stop, content = r["stop_reason"], r["content"]
        text = "".join(b.get("text", "") for b in content if b["type"] == "text")
        uses = [b for b in content if b["type"] == "tool_use"]
        if stop == "tool_use" and uses:
            if turn == max_turns:
                return end("tool_after_none", text)
            called = True
            messages.append({"role": "assistant", "content": content})   # giữ nguyên, không sửa block nào
            with ThreadPoolExecutor(len(uses)) as pool:                  # chạy song song, map giữ đúng thứ tự
                results = list(pool.map(lambda b: run_tool(b, tools, call), uses))
            messages.append({"role": "user", "content": results})        # mọi kết quả trong MỘT message kế tiếp
        elif stop == "end_turn":
            messages.append({"role": "assistant", "content": content})
            if need_tool and not called:
                # auto không bảo đảm có lời gọi tool: nhắc một lần trong prompt, vẫn không gọi thì báo rõ.
                if nudged or turn >= max_turns - 1:
                    return end("no_tool_call", text)
                nudged = True
                messages.append({"role": "user", "content": "Look it up with a tool first, then answer."})
                continue
            return end("completed", text)
        else:
            # max_tokens, refusal, schema_enforcement_failed...: lời gọi có thể dở dang nên không chạy.
            return end(stop, text)
    return end("max_turns")


def protocol_errors(messages):
    """Kiểm lịch sử: mỗi tool_use có đúng một tool_result cùng id, tất cả nằm đầu message user ngay sau đó."""
    errors, seen = [], set()
    for i, m in enumerate(messages):
        blocks = m["content"] if isinstance(m["content"], list) else []
        ids = [b["id"] for b in blocks if b["type"] == "tool_use"]
        if ids:
            nxt = messages[i + 1] if i + 1 < len(messages) else {"role": None, "content": []}
            head = nxt["content"][:len(ids)] if isinstance(nxt["content"], list) else []
            got = [b.get("tool_use_id") for b in head if b["type"] == "tool_result"]
            if nxt["role"] != "user" or sorted(got) != sorted(ids):
                errors.append(f"message {i}: tool_use {ids}, message sau trả {got}")
            if seen & set(ids) or len(set(ids)) != len(ids):
                errors.append(f"message {i}: id bị trùng")
            seen |= set(ids)
        prev = messages[i - 1]["content"] if i and isinstance(messages[i - 1]["content"], list) else []
        asked = {b["id"] for b in prev if b["type"] == "tool_use"}
        errors += [f"message {i}: tool_result lạ {b['tool_use_id']}" for b in blocks
                   if b["type"] == "tool_result" and b["tool_use_id"] not in asked]
    return errors


# ---------- Chạy thật ----------

SCENARIOS = {
    "song-song": "Describe the tables orders and customers. Which columns are NOT NULL in each? Look up both tables in the same turn.",
    "loi": "Describe the table named order and list its columns.",
}


def facts(row):
    """Đếm từ lịch sử: lượt có nhiều tool_use nhất, số lỗi, sau lỗi có gọi lại thành công không."""
    blocks = [m["content"] for m in row["messages"] if isinstance(m["content"], list)]
    results = [b for c in blocks for b in c if b["type"] == "tool_result"]
    bad = [i for i, b in enumerate(results) if b["is_error"]]
    return {"parallel": max([sum(b["type"] == "tool_use" for b in c) for c in blocks] or [0]), "calls": len(results),
            "errors": len(bad), "recovered": bool(bad) and any(not b["is_error"] for b in results[bad[0] + 1:])}


def show(row):
    lines = []
    for m in row["messages"]:
        for b in m["content"] if isinstance(m["content"], list) else [{"type": "text", "text": m["content"]}]:
            if b["type"] == "text" and b["text"].strip():
                lines.append(f"{m['role']:<10} {b['text'].strip()[:400]}")
            elif b["type"] == "tool_use":
                lines.append(f"{m['role']:<10} tool_use    {b['id']} {b['name']} {json.dumps(b['input'], ensure_ascii=False)}")
            elif b["type"] == "tool_result":
                lines.append(f"{m['role']:<10} tool_result {b['tool_use_id']} is_error={b['is_error']} "
                             + " / ".join(b["content"].strip().splitlines())[:200])
        lines.append("")
    return lines


def report():
    rows = [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines()]
    broken = [r for r in rows if r["protocol_errors"] or r["status"] == "request_failed"]
    md = ["# Vòng lặp tool use với model thật chạy local", "",
          f"Sinh bởi `agent/loop.py`. Model: {rows[0]['model']} qua `{rows[0]['base_url']}/v1/messages`. Mỗi kịch bản {RUNS} lần.", "",
          "Bảng này kiểm phần việc của vòng lặp. Model nhỏ trả lời đúng hay không thì không chấm.", "",
          "| Kịch bản | Lần | Trạng thái | Số lời gọi | Nhiều nhất trong một lượt | is_error | Sau lỗi gọi lại được | Sai giao thức |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        f = facts(r)
        md.append(f"| {r['scenario']} | {r['run']} | {r['status']} | {f['calls']} | {f['parallel']} | {f['errors']} | "
                  f"{('có' if f['recovered'] else 'không') if f['errors'] else '-'} | {len(r['protocol_errors'])} |")
    md += ["", f"Mỗi `tool_use` có đúng một `tool_result` cùng id trong message kế tiếp: {len(rows) - len(broken)}/{len(rows)} lần chạy."]
    par = next((r for r in rows if facts(r)["parallel"] > 1), None)
    err = next((r for r in rows if facts(r)["recovered"]), None) or next((r for r in rows if facts(r)["errors"]), None)
    for title, r in (("Một lần gọi song song", par), ("Một lần tool báo lỗi", err)):
        md += ["", f"## {title}", ""] + (["~~~"] + show(r)[:-1] + ["~~~"] if r else ["Không gặp trong các lần chạy này."])
    OUT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[6:6 + 5 + len(rows)]))
    return 1 if broken or not par or not err else 0


def main():
    if sys.argv[1:] not in ([], ["report"]):
        sys.exit(__doc__)
    if not sys.argv[1:]:
        rows = []
        with McpServer() as server:
            tools = claude_tools(server.list_tools(), allowed_names())
            for name, task in SCENARIOS.items():
                for n in range(1, RUNS + 1):
                    try:
                        r = run(task, tools, server.call)
                    except (RuntimeError, OSError) as e:
                        r = {"status": "request_failed", "text": str(e), "messages": []}
                    rows.append(dict(r, scenario=name, run=n, model=MODEL, base_url=BASE_URL,
                                     protocol_errors=protocol_errors(r["messages"])))
                    print(name, n, r["status"], flush=True)
        LOG.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sys.exit(report())


if __name__ == "__main__":
    main()

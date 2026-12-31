"""Gọi Claude Code (`claude -p`) một lần, trả JSON theo schema. Lỗi và timeout là kết quả, không raise."""
import asyncio
import json
import os
import signal
import time

MODEL = os.environ.get("LAB_MODEL", "sonnet")
MAX_TURNS = 15  # baseline_long.py nâng lên cho cả hai bên vì dữ liệu dài


def _error(status, message, t0, **extra):
    return dict({"status": status, "error": message, "data": None, "seconds": round(time.monotonic() - t0, 1),
                 "calls": 1, "tokens_in": None, "tokens_out": None, "usd": None}, **extra)


async def ask(prompt, system, schema, cwd, tools="", timeout=60):
    """tools="" là không có tool nào. Tool đọc file chỉ đọc được trong cwd vì phiên chạy ở chế độ dontAsk."""
    cmd = ["claude", "-p", prompt, "--model", MODEL, "--system-prompt", system, "--json-schema", json.dumps(schema),
           "--output-format", "stream-json", "--verbose", "--max-turns", str(MAX_TURNS), "--tools", tools,
           "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
           "--permission-mode", "dontAsk"]
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    t0 = time.monotonic()
    p = await asyncio.create_subprocess_exec(
        *cmd, cwd=str(cwd), env=env, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, start_new_session=True)
    try:
        out, err = await asyncio.wait_for(p.communicate(), timeout)
    except asyncio.TimeoutError:
        return _error("timeout", f"quá {timeout} giây", t0)
    finally:
        if p.returncode is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await p.wait()

    events = []
    for line in out.decode("utf-8", "replace").splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    end = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if end is None:
        return _error("error", (err.decode("utf-8", "replace").strip() or f"claude thoát mã {p.returncode}")[-500:], t0)

    used = [{"tool": c["name"], "input": c["input"]} for e in events if e.get("type") == "assistant"
            for c in e["message"]["content"] if c["type"] == "tool_use" and c["name"] != "StructuredOutput"]
    usage = end.get("modelUsage", {})
    r = {"status": "ok", "error": None, "data": end.get("structured_output"),
         "seconds": round(time.monotonic() - t0, 1), "calls": 1,
         "tokens_in": sum(u["inputTokens"] + u["cacheReadInputTokens"] + u["cacheCreationInputTokens"] for u in usage.values()),
         "tokens_out": sum(u["outputTokens"] for u in usage.values()),
         "usd": end.get("total_cost_usd"), "models": sorted(usage),
         "tools_available": init.get("tools", []), "tools_used": used}
    if end.get("is_error") or not isinstance(r["data"], dict):
        r.update(status="error", data=None, error=str(end.get("result") or end.get("subtype"))[:500])
    # Không để đường dẫn thư mục tạm lọt vào log.
    return json.loads(json.dumps(r, ensure_ascii=False).replace(os.path.realpath(cwd), "<nguồn>"))

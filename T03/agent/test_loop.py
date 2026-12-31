"""Kiểm vòng lặp và request bằng một API GIẢ chạy HTTP trên 127.0.0.1. Không gọi model nào.

API giả từ chối đúng những gì tài liệu Claude ghi là trả 400: ép gọi tool, schema strict sai, thiếu hoặc lệch tool_result.
Tool thì thật: schema và kết quả lấy từ MCP server specpilot.

    python3 agent/test_loop.py
"""
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import loop

BANNED = {"$schema", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "oneOf", "not", "nullable"}


def schema_problem(s, path="input_schema"):
    if BANNED & set(s):
        return f"{path}: từ khoá không hỗ trợ {sorted(BANNED & set(s))}"
    if "format" in s and s["format"] not in loop.FORMATS:
        return f"{path}: format {s['format']}"
    if s.get("type") == "object" and s.get("additionalProperties") is not False:
        return f"{path}: additionalProperties phải là false"
    for k, v in s.get("properties", {}).items():
        if schema_problem(v, f"{path}.{k}"):
            return schema_problem(v, f"{path}.{k}")
    return schema_problem(s["items"], path + "[]") if isinstance(s.get("items"), dict) else None


def request_problem(body):
    """Lý do API trả 400, hoặc None. Luật của Claude Opus 5.5, Sonnet 5.5 trở lên."""
    if body.get("tool_choice", {}).get("type") in ("any", "tool"):
        return 'tool_choice: type "tool" and "any" are not supported for this model.'
    for t in body.get("tools", []):
        if t.get("strict") and schema_problem(t["input_schema"]):
            return f"tools.{t['name']}: {schema_problem(t['input_schema'])}"
    return "; ".join(loop.protocol_errors(body["messages"])) or None


class FakeApi:
    """Trả lần lượt các câu trả lời viết sẵn và giữ lại mọi request nhận được."""

    def __init__(self, *replies):
        api, self.replies, self.requests = self, list(replies), []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                api.requests.append(body)
                problem = request_problem(body)
                if problem:
                    code, out = 400, {"type": "error", "error": {"type": "invalid_request_error", "message": problem}}
                else:
                    code, (stop, content) = 200, api.replies.pop(0)
                    out = {"role": "assistant", "stop_reason": stop, "content": content}
                raw = json.dumps(out).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()

    def send(self, body):
        return loop.post(body, self.url)


def use(i, name, **args):
    return {"type": "tool_use", "id": i, "name": name, "input": args}


DONE = ("end_turn", [{"type": "text", "text": "xong"}])


class LoopTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mcp = loop.McpServer()
        cls.raw = cls.mcp.list_tools()
        cls.tools = loop.claude_tools(cls.raw, loop.allowed_names())

    @classmethod
    def tearDownClass(cls):
        cls.mcp.__exit__()

    def go(self, *replies, call=None, **kw):
        with FakeApi(*replies) as api:
            r = loop.run("hỏi", self.tools, call or self.mcp.call, send=api.send, **kw)
        return r, api.requests

    # --- AG 03: trả tool_result ---

    def test_goi_song_song_tra_chung_mot_message_dung_id(self):
        # Tool đầu chậm hơn: kết quả vẫn phải theo đúng id, và ba lời gọi phải chạy cùng lúc.
        together = threading.Barrier(3, timeout=5)

        def call(name, args):
            together.wait()
            time.sleep(0.2 if args["table"] == "orders" else 0)
            return self.mcp.call(name, args)

        content = [{"type": "text", "text": "để tôi xem"}, use("a", "db_describe_table", table="orders"),
                   use("b", "db_describe_table", table="customers"), use("c", "db_describe_table", table="order_items")]
        r, requests = self.go(("tool_use", content), DONE, call=call)

        self.assertEqual(r["status"], "completed")
        self.assertEqual(len(requests[1]["messages"]), 3)
        self.assertEqual(requests[1]["messages"][1], {"role": "assistant", "content": content})
        reply = requests[1]["messages"][2]
        self.assertEqual((reply["role"], [b["tool_use_id"] for b in reply["content"]]), ("user", ["a", "b", "c"]))
        for block, table in zip(reply["content"], ["orders", "customers", "order_items"]):
            self.assertTrue(block["content"].startswith(f"Bảng {table}:"))
            self.assertFalse(block["is_error"])

    def test_mot_tool_loi_khong_lam_mat_ket_qua_khac(self):
        r, requests = self.go(("tool_use", [use("a", "db_describe_table", table="order"), use("b", "db_describe_table", table="orders"),
                                            use("c", "db_delete_row", table="orders", id=1)]), DONE)
        a, b, c = requests[1]["messages"][2]["content"]
        self.assertEqual([x["is_error"] for x in (a, b, c)], [True, False, True])
        self.assertIn("db_search_tables", a["content"])      # server nói phải làm gì tiếp
        self.assertIn("Chỉ dùng được", c["content"])         # tool bị deny không tới được server
        self.assertEqual(r["status"], "completed")

    def test_tool_treo_hoac_no_van_thanh_is_error(self):
        for error, hint in ((loop.ToolFailure("Tool không trả lời. Thử lại một lần."), "Thử lại"), (KeyError("x"), "báo người dùng")):
            def call(name, args):
                raise error
            _, requests = self.go(("tool_use", [use("a", "db_describe_table", table="orders")]), DONE, call=call)
            block = requests[1]["messages"][2]["content"][0]
            self.assertTrue(block["is_error"])
            self.assertIn(hint, block["content"])

    def test_stop_reason_khac_tool_use_thi_khong_chay_tool(self):
        for stop in ("max_tokens", "schema_enforcement_failed", "refusal"):
            r, requests = self.go((stop, [use("a", "db_describe_table", table="orders")]), call=self.fail)
            self.assertEqual((r["status"], len(requests)), (stop, 1))

    # --- PE 11: tool_choice và strict ---

    def test_request_dung_auto_va_strict(self):
        _, requests = self.go(("tool_use", [use("a", "db_describe_table", table="orders")]), DONE)
        for body in requests:
            self.assertEqual(body["tool_choice"], {"type": "auto"})
            self.assertEqual({t["name"] for t in body["tools"]}, {"db_search_tables", "db_describe_table"})
            for t in body["tools"]:
                self.assertIs(t["strict"], True)
                self.assertIs(t["input_schema"]["additionalProperties"], False)
                self.assertIsNone(schema_problem(t["input_schema"]))

    def test_luot_cuoi_dung_none(self):
        one = ("tool_use", [use("a", "db_describe_table", table="orders")])
        two = ("tool_use", [use("b", "db_describe_table", table="customers")])
        r, requests = self.go(one, two, DONE, max_turns=3)
        self.assertEqual([b["tool_choice"]["type"] for b in requests], ["auto", "auto", "none"])
        self.assertEqual(r["status"], "completed")

    def test_auto_ma_model_khong_goi_tool_thi_nhac_mot_lan(self):
        r, requests = self.go(DONE, ("tool_use", [use("a", "db_describe_table", table="orders")]), DONE)
        self.assertEqual((r["status"], len(requests)), ("completed", 3))
        r, requests = self.go(DONE, DONE)
        self.assertEqual((r["status"], len(requests)), ("no_tool_call", 2))

    def test_ep_goi_tool_bi_chan_truoc_khi_gui(self):
        for forced in ("any", "tool"):
            self.assertRaises(ValueError, loop.build_request, [], self.tools, None, forced)

    def test_moi_tool_cua_server_deu_doi_duoc_sang_strict(self):
        tools = loop.claude_tools(self.raw, {t["name"] for t in self.raw})
        self.assertEqual(len(tools), 4)
        for before, after in zip(self.raw, tools):
            self.assertIsNone(schema_problem(after["input_schema"]))
            self.assertEqual(after["input_schema"]["required"], before["inputSchema"]["required"])
        lost = loop.strict_schema({"type": "integer", "minimum": 1, "description": "Số dòng."})
        self.assertEqual(lost, {"type": "integer", "description": 'Số dòng. Ràng buộc: {"minimum": 1}'})

    # --- Kiểm chính API giả: request sai thì phải bị 400 ---

    def test_api_gia_tu_choi_request_sai(self):
        good = loop.build_request([{"role": "user", "content": "hỏi"}], self.tools)
        raw = [{"name": t["name"], "strict": True, "input_schema": t["inputSchema"]} for t in self.raw]
        ask = {"role": "assistant", "content": [use("a", "x"), use("b", "x")]}
        a, b = ({"type": "tool_result", "tool_use_id": i, "content": ""} for i in "ab")
        history = [{"role": "user", "content": "hỏi"}, ask]
        bad = {"ép any": dict(good, tool_choice={"type": "any"}),
               "ép tool": dict(good, tool_choice={"type": "tool", "name": "db_describe_table"}),
               "schema MCP gửi thẳng": dict(good, tools=raw),
               "thiếu một kết quả": dict(good, messages=history + [{"role": "user", "content": [a]}]),
               "tách hai message": dict(good, messages=history + [{"role": "user", "content": [a]}, {"role": "user", "content": [b]}]),
               "chữ đứng trước kết quả": dict(good, messages=history + [{"role": "user", "content": [{"type": "text", "text": "x"}, a, b]}])}
        with FakeApi(DONE) as api:
            for name, body in bad.items():
                with self.subTest(name), self.assertRaisesRegex(RuntimeError, "HTTP 400"):
                    api.send(body)
            self.assertEqual(api.send(good)["stop_reason"], "end_turn")


if __name__ == "__main__":
    unittest.main(verbosity=2)

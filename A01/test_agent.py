"""Kiểm vòng lặp bằng model GIẢ (câu trả lời viết sẵn), không gọi Claude. Phủ các stop reason khó ép bằng model thật.

    python3 test_agent.py
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import agent
import workspace


def fake(*replies):
    it = iter(replies)

    def caller(system, prompt, model, timeout):
        r = next(it)
        if isinstance(r, Exception):
            raise r
        stop, text = r if isinstance(r, tuple) else ("end_turn", r)
        return {"api_stop": stop, "text": text, "tokens": 100, "cost": 0}
    return caller


READ = '{"tool":"read_file","input":{"path":"specs/coupon.md"}}'


class Loop(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = workspace.make(Path(self.tmp.name) / "ws", build=False)

    def tearDown(self):
        self.tmp.cleanup()

    def go(self, *replies, **kw):
        return agent.run(self.ws, caller=fake(*replies), **kw)["status"]

    def test_stop_reasons(self):
        for stop, status in [("max_tokens", "truncated"), ("refusal", "refusal"), ("gi_do_moi", "unknown_stop"),
                             (None, "unknown_stop")]:
            self.assertEqual(self.go((stop, '{"final":"x"}')), status, stop)

    def test_pause_turn_chay_tiep(self):
        self.assertEqual(self.go(("pause_turn", ""), '{"blocked":"x"}'), "blocked")

    def test_gioi_han(self):
        self.assertEqual(self.go(READ, READ, READ), "repeated_call")
        self.assertEqual(self.go(READ, limits={"max_turns": 1}), "max_turns")
        self.assertEqual(self.go(READ, limits={"max_tokens": 100}), "token_budget")
        self.assertEqual(self.go(limits={"run_timeout": 0}), "timeout")
        self.assertEqual(self.go(subprocess.TimeoutExpired("claude", 1)), "timeout")

    def test_loi_model_va_dinh_dang(self):
        self.assertEqual(self.go(RuntimeError("429")), "model_error")
        self.assertEqual(self.go("chữ", "[]", "{}"), "bad_output")

    def test_bao_xong_som_bi_cong_chan(self):
        self.assertEqual(self.go('{"final":"xong"}', '{"final":"xong"}'), "gate_failed")

    def test_sua_dung_thi_xong(self):
        fix = '{"tool":"replace","input":{"path":"%s","old":"total <= ","new":"total < "}}' % workspace.SERVICE
        self.assertEqual(self.go(fix, '{"final":"xong"}'), "completed")

    def test_quyen_cua_tool(self):
        for args in [{"path": "../x"}, {"path": "/etc/hosts"}]:
            self.assertRaises(agent.Denied, agent.read_file, self.ws, 1, **args)
        for path in [workspace.TEST, "pom.xml", "src/main/../test/x"]:
            self.assertRaises(agent.Denied, agent.replace, self.ws, 1, path, "a", "b")

    def test_tool_bia_va_sai_tham_so_khong_lam_sap(self):
        self.assertEqual(self.go('{"tool":"deploy","input":{}}', '{"tool":"read_file","input":{"x":1}}',
                                 '{"blocked":"x"}'), "blocked")

    def test_che_secret(self):
        self.assertNotIn("abc123", agent.short({"token": "abc123"}))
        self.assertNotIn("abc123", agent.short("Authorization: Bearer abc123"))
        self.assertNotIn("abc123", agent.short({"new": 'String password = "abc123";'}))   # nháy bị escape

    def trace(self, *replies, **kw):
        """Chạy có ghi log. Trả (kết quả, log thô), và đòi dòng cuối luôn là `end` cùng status."""
        log = Path(self.tmp.name) / "t.jsonl"
        log.unlink(missing_ok=True)
        r = agent.run(self.ws, caller=fake(*replies), log=str(log), **kw)
        raw = log.read_text(encoding="utf-8")
        last = json.loads(raw.splitlines()[-1])
        self.assertEqual((last["event"], last["status"]), ("end", r["status"]))
        return r, raw

    def test_loi_la_trong_tool_khong_lam_sap(self):
        r, raw = self.trace(r'{"tool":"read_file","input":{"path":"a\u0000b"}}', '{"blocked":"x"}')
        self.assertEqual(r["status"], "blocked")
        self.assertIn("ValueError", raw)

    def test_cong_khong_chay_duoc_test(self):
        with mock.patch.object(workspace, "run_tests", side_effect=FileNotFoundError("mvn")):
            r, _ = self.trace('{"final":"xong"}')
        self.assertEqual(r["status"], "gate_error")
        self.assertIn("mvn", r["reason"])

    def test_loi_ngoai_du_kien_van_co_end(self):
        self.assertEqual(self.trace(KeyError("usage"))[0]["status"], "harness_error")
        self.assertEqual(self.trace(r'{"blocked":"\ud800"}')[0]["status"], "blocked")   # surrogate lẻ, không ghi được UTF-8

    def test_che_secret_o_dong_end(self):
        r, raw = self.trace('{"blocked":"token=abc123 password: hunter2"}')
        for s in ("abc123", "hunter2"):
            self.assertNotIn(s, raw + r["reason"])
        with mock.patch.object(workspace, "run_tests", return_value=(True, "")):
            self.assertNotIn("abc123", self.trace('{"final":"token=abc123"}')[1])


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Kiểm lớp vận hành bằng model giả. Không gọi Claude, không gọi mạng."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ops

RANGE = "bee896f..0fa6d14"
OK = lambda: [("giả", True, "")]


def good(ver, text, meta):
    meta.update(models=[ver["model"]], in_tokens=100, out_tokens=10, cost_usd=0.01)
    commits = json.loads(text.split("<commits>\n")[1].split("\n</commits>")[0])
    return {"items": [{"section": "feature", "text": "Thêm phần mới", "commits": [c["commit"] for c in commits]}],
            "skipped": []}


class Ops(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.state = Path(d.name) / "state.json"
        self.state.write_text('{"enabled": true, "current": "1.3.0", "previous": null}')
        for o, k, v in ((ops, "TRACE", Path(d.name) / "logs/t.jsonl"), (ops.rn, "STATE", self.state)):
            p = mock.patch.object(o, k, v)
            p.start()
            self.addCleanup(p.stop)

    def go(self, call=good, **k):
        k.setdefault("checks", OK)
        return ops.run("v1.0", RANGE, call=call, **k)

    def test_trace_day_du_va_khop_chi_phi(self):
        end, note = self.go()
        r, = ops.runs()
        self.assertEqual((end["status"], r["status"]), ("ok", "ok"))
        self.assertEqual([s["name"] for s in r["spans"]], ["preflight", "budget", "collect", "model", "gate", "render"])
        self.assertTrue(all(s["trace_id"] == end["trace_id"] and s["parent_id"] == end["span_id"] for s in r["spans"]))
        self.assertEqual((r["usd"], r["tokens"], r["unknown"]), (0.01, (100, 10), 0))
        self.assertIn("Thêm phần mới", note)
        self.assertNotIn("Thêm phần mới", ops.TRACE.read_text())   # trace không giữ nội dung

    def test_cong_kiem_tra_lai_thi_tinh_ca_hai_lan_goi(self):
        n = []

        def second(ver, text, meta):
            n.append(1)
            out = good(ver, text, meta)
            return out if len(n) == 2 else {"items": [], "skipped": []}
        self.go(second)
        r, = ops.runs()
        self.assertEqual((r["status"], r["calls"], r["usd"]), ("ok", 2, 0.02))
        self.assertEqual([s["attrs"]["attempt"] for s in r["spans"] if s["name"] == "model"], [1, 2])

    def test_het_ngan_sach_thi_khong_goi(self):
        end, _ = self.go(lambda *a: self.fail("đã gọi model"), cap=0.1)
        self.assertEqual(end["status"], "refused_budget")

    def test_cap_khong_nang_duoc_tran(self):
        with mock.patch.dict(ops.STACK, day_cap_usd=0.1):
            self.assertEqual(self.go(cap=99)[0]["status"], "refused_budget")

    def test_lan_goi_khong_ro_gia_tinh_muc_toi_da(self):
        def timeout(ver, text, meta):
            raise ops.rn.Stop("model quá 120 giây")
        self.assertEqual(self.go(timeout)[0]["status"], "failed")
        r, = ops.runs()
        self.assertEqual((r["usd"], r["unknown"], r["usd_cap"]), (0, 1, 0.3))

    def test_tien_trinh_chet_giua_chung_van_bi_tinh(self):
        ops.Tracer(kind="op", tag="v1", range="", version="1.3.0", prompt_fp="", model="m", max_usd_per_call=0.3)
        self.assertEqual(ops.runs()[0]["status"], "crashed")
        self.assertEqual(ops.spent(ops.now()[:10]), 0.3)

    def test_sai_stack_thi_khong_goi(self):
        end, _ = self.go(lambda *a: self.fail("đã gọi model"), checks=lambda: [("claude", False, "9.9")])
        self.assertEqual(end["status"], "refused_stack")

    def test_kill_switch_w03_van_chan(self):
        self.state.write_text('{"enabled": false, "current": "1.3.0", "previous": null}')
        end, _ = self.go(lambda *a: self.fail("đã gọi model"))
        self.assertIn("kill switch", end["reason"])

    def test_secret_trong_noi_dung_thi_chan_truoc_khi_gui(self):
        for s in ("Bearer " + "a1" * 12, "xox" + "b-1234567890ab", "-----BEGIN RSA " + "PRIVATE KEY-----"):
            data = {"repo": "o/r", "base": "a" * 40, "head": "b" * 40, "commits": [
                {"commit": "aaaaaa1", "pr": None, "subject": "feat: x", "body": s, "files": []}]}
            with mock.patch.object(ops.rn, "collect", return_value=data):
                end, _ = self.go(lambda *a: self.fail("đã gọi model"))
            self.assertEqual(end["status"], "blocked_secret")
            self.assertNotIn(s, ops.TRACE.read_text())

    def test_trace_ghi_cache_va_ly_do_dung(self):
        raw = json.dumps({"subtype": "success", "stop_reason": "end_turn", "total_cost_usd": 0.01,
                          "modelUsage": {"claude-sonnet-5-6": {}}, "structured_output": {"items": [], "skipped": []},
                          "usage": {"input_tokens": 1, "cache_read_input_tokens": 70, "cache_creation_input_tokens": 9}})
        proc = mock.Mock(returncode=0, **{"communicate.return_value": (raw, ""), "poll.return_value": 0})
        with mock.patch.object(ops.rn.subprocess, "Popen", return_value=proc), \
                mock.patch.object(ops.rn, "collect", return_value={"repo": "o/r", "base": "a" * 40, "head": "b" * 40,
                                                                  "commits": []}):
            self.go(None)
        a = [s for s in ops.runs()[0]["spans"] if s["name"] == "model"][0]["attrs"]
        self.assertEqual((a["cache_read"], a["cache_write"], a["stop_reason"]), (70, 9, "end_turn"))
        self.assertIs(ops.rn.json, json)

    def test_dien_tap_moi_dang_khoa(self):
        with mock.patch.dict(os.environ):
            d = ops.drill_secret(call=good, checks=OK)
        self.assertTrue(d["ok"], d)
        self.assertEqual(set(d["cases"]), set(ops.DRILL))

    def test_trace_khong_giu_output_bi_tu_choi(self):
        def bad(ver, text, meta):
            out = good(ver, text, meta)
            out["items"][0]["text"] = "xem https://rieng.example/NOIDUNGRIENG"
            return out
        with mock.patch("sys.stderr"):
            self.assertEqual(self.go(bad)[0]["status"], "failed")
        self.assertNotIn("NOIDUNGRIENG", ops.TRACE.read_text())
        self.assertIn("| 2 |", ops.cost_lines()[2])   # một lần chạy, hai lần gọi

    def test_range_la_khoa_thi_khong_vao_trace(self):
        with self.assertRaises(ops.rn.Stop):
            ops.run("v1.0", "gh" + "p_" + "a" * 36 + "..HEAD", call=good, checks=OK)
        self.assertEqual(ops.rows(), [])

    def test_ctrl_c_tinh_mot_lan_khong_ro_gia(self):
        def stop(*a):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.go(stop)
        r, = ops.runs()
        self.assertEqual((r["status"], r["unknown"], r["spans"][-1]["status"]), ("failed", 1, "error"))

    def test_moi_truong_bi_loc(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "x", "GH_TOKEN": "y"}):
            ops.sanitize_env()
            self.assertLessEqual(set(os.environ), set(ops.STACK["env_allow"]))

    def test_hai_lan_chay_cung_luc(self):
        with ops.only_one(), self.assertRaises(ops.rn.Stop):
            self.go()


if __name__ == "__main__":
    unittest.main()

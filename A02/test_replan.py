#!/usr/bin/env python3
"""Kiểm kiểu của kế hoạch và vòng lập lại, dùng planner và executor giả. Không gọi model, không chạy mvn."""
import json
import tempfile
import unittest
from pathlib import Path

import replan
from replan import Check, PlanError, Step, parse_steps


def raw(*checks, **kw):
    return json.dumps({"steps": [dict({"id": "S1", "goal": "làm", "done_when": list(checks)}, **kw)]})


HAS = {"type": "file_exists", "path": "a"}


class Schema(unittest.TestCase):
    def test_ke_hoach_dung(self):
        self.assertEqual(parse_steps(raw(HAS))[0].done_when, [Check("file_exists", "a")])

    def test_ke_hoach_sai_kieu_bi_tu_choi(self):
        for bad in (raw(), raw("trông ổn"), raw({"type": "code_dep"}), raw({"type": "file_contains", "path": "a"}), raw({"type": "bash", "text": "rm"}),
                    raw({"type": "file_exists", "path": "../x"}), raw(HAS, id=""), raw(HAS, status="done"), raw(HAS, done_when="xong"),
                    '{"steps": []}', "không phải json"):
            with self.subTest(bad), self.assertRaises(PlanError):
                parse_steps(bad)

    def test_khong_dung_lai_id_cu(self):
        with self.assertRaises(PlanError):
            parse_steps(raw(HAS), taken=["S1"])


class Loop(unittest.TestCase):
    def run_loop(self, plans, act):
        with tempfile.TemporaryDirectory() as d:
            ws, asked, it = Path(d), [], iter(plans)

            def planner(plan, failure):
                asked.append(failure)
                return [Step(i, i, [Check("file_exists", i)]) for i in next(it)]
            status, plan = replan.execute_plan("g", ws, planner, lambda s: act(ws, s.id))
            return status, plan, asked

    def test_khong_hong_thi_khong_lap_lai(self):
        status, plan, asked = self.run_loop([["a", "b"]], lambda ws, i: (ws / i).touch())
        self.assertEqual((status, plan.version, len(asked)), ("completed", 1, 1))

    def test_hong_thi_lap_lai_va_giu_buoc_da_xong(self):
        ran = []

        def act(ws, i):
            ran.append(i)
            return "xong rồi" if i == "b" else (ws / i).touch()     # b nói xong nhưng không làm
        status, plan, asked = self.run_loop([["a", "b", "c"], ["d"]], act)
        self.assertEqual((status, plan.version, ran), ("completed", 2, ["a", "b", "d"]))
        self.assertEqual([s.id for s in plan.steps], ["a", "d"])
        self.assertEqual((asked[1]["step"]["id"], asked[1]["executor"]), ("b", "xong rồi"))

    def test_hong_mai_thi_dung_cho_nguoi(self):
        status, plan, asked = self.run_loop([[f"x{i}"] for i in range(9)], lambda ws, i: "blocked")
        self.assertEqual((status, len(asked)), ("need_human", 1 + replan.MAX_REPLANS))

    def test_planner_tra_rong(self):
        act = lambda ws, i: (ws / i).touch() if i == "a" else "blocked"
        self.assertEqual(self.run_loop([["a", "b"], []], act)[0], "completed")      # a đã xong, b không cần nữa
        self.assertEqual(self.run_loop([["b"], []], act)[0], "need_human")          # chưa xong gì mà bỏ hết việc

    def test_buoc_sau_lam_hong_buoc_truoc(self):
        def act(ws, i):
            (ws / i).touch()
            if i == "b":
                (ws / "a").unlink()
        status, plan, asked = self.run_loop([["a", "b"], ["c"]], act)
        self.assertEqual((status, plan.version, asked[1]["step"]["id"]), ("completed", 2, "a"))


if __name__ == "__main__":
    unittest.main()

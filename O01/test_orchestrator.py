#!/usr/bin/env python3
"""Kiểm phần điều phối bằng model giả, không gọi Claude: python3 test_orchestrator.py"""
import asyncio
import json
import unittest

import orchestrator
import router
import workers

INC = {"id": "INC-03", "ticket": "thử"}
GOOD = {"cause": "pool_qua_nho", "missing": "", "findings": [
    {"claim": "a", "file": "order-service.yml", "quote": "maximum-pool-size:   10"},
    {"claim": "b", "file": "order-service.yml", "quote": "maximum-pool-size: 99"}]}


def reply(data=None, status="ok"):
    return {"status": status, "error": None if status == "ok" else status, "data": data, "seconds": 0, "calls": 1,
            "tokens_in": 0, "tokens_out": 0, "usd": 0}


class Fake:
    """Trả lời theo schema được hỏi, đếm số worker chạy cùng lúc."""
    def __init__(self, sources=(), bad=None, route="log"):
        self.sources, self.bad, self.route = sources, bad or {}, route
        self.now = self.peak = self.started = 0
        self.final_prompt = None

    async def __call__(self, prompt, system, schema, cwd, tools="", timeout=60):
        if schema is orchestrator.PLAN_SCHEMA:
            return reply({"subtasks": [{"source": s, "question": f"q{i}"} for i, s in enumerate(self.sources)]})
        if schema is router.SCHEMA:
            return reply({"route": self.route, "reason": ""})
        if schema is orchestrator.FINAL_SCHEMA:
            self.final_prompt = prompt
            return reply({"cause": "pool_qua_nho", "explanation": "", "used_workers": []})
        self.started += 1
        self.now += 1
        self.peak = max(self.peak, self.now)
        await asyncio.sleep(0.02)
        self.now -= 1
        bad = self.bad.get(cwd.name)
        if bad == "raise":
            raise RuntimeError("hỏng")
        return reply(status=bad) if bad else reply(json.loads(json.dumps(GOOD)))


def go(module, fake):
    events = []
    r = asyncio.run(module.run(INC, lambda e, **kv: events.append(dict(kv, event=e)), ask=fake))
    return r, events


class OrchestratorTest(unittest.TestCase):
    def test_cap_cuts_extra_tasks(self):
        fake = Fake(["log", "db", "config", "log", "db"])
        r, ev = go(orchestrator, fake)
        self.assertEqual((fake.started, len(r["dropped"])), (3, 2))
        self.assertEqual(len(ev[0]["dropped"]), 2)

    def test_workers_run_in_parallel(self):
        fake = Fake(["log", "db", "config"])
        go(orchestrator, fake)
        self.assertEqual(fake.peak, 3)

    def test_timeout_and_crash_are_reported_not_raised(self):
        fake = Fake(["log", "db", "config"], bad={"db": "timeout", "log": "raise"})
        r, _ = go(orchestrator, fake)
        self.assertEqual([s["status"] for s in r["steps"] if s["step"] == "worker"], ["error", "timeout", "ok"])
        self.assertIn('"status": "timeout"', fake.final_prompt)
        self.assertEqual(r["status"], "ket_luan")

    def test_all_workers_down_goes_to_human(self):
        fake = Fake(["log", "db"], bad={"db": "timeout", "log": "error"})
        r, _ = go(orchestrator, fake)
        self.assertEqual((r["status"], r["cause"]), ("loi", workers.UNKNOWN))
        self.assertIsNone(fake.final_prompt)

    def test_quote_is_checked_against_file(self):
        r, _ = go(orchestrator, Fake(["config"]))
        self.assertEqual([f["quote_ok"] for f in r["steps"][1]["data"]["findings"]], [True, False])


class RouterTest(unittest.TestCase):
    def test_one_worker_only(self):
        fake = Fake(route="config")
        r, _ = go(router, fake)
        self.assertEqual((fake.started, r["cause"]), (1, "pool_qua_nho"))

    def test_unsure_goes_to_human(self):
        fake = Fake(route="unsure")
        r, _ = go(router, fake)
        self.assertEqual((fake.started, r["status"]), (0, "chuyen_nguoi"))


if __name__ == "__main__":
    unittest.main()

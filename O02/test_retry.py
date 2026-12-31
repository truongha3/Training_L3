#!/usr/bin/env python3
"""Kiểm retry, ngân sách và hệ ghép bằng model giả, không gọi Claude: python3 test_retry.py"""
import asyncio
import io
import json
import unittest
import urllib.error

import gateway
import inject
import triage
from budget import Budget, BudgetExhausted
from retry import MAX_RETRIES, ToolError, backoff, call_with_retry, classify

INC = {"id": "INC-04", "ticket": "thử"}
QUOTES = {"db": "status-1142.txt", "log": "order-service.log", "config": "order-service.yml"}


def quiet(*a, **k):
    pass


def reply(data, tokens=100, usd=0):
    return {"status": "ok", "error": None, "data": data, "seconds": 0, "calls": 1, "tokens_in": tokens, "tokens_out": 0, "usd": usd}


class Model:
    """Model giả: giao cả ba nguồn, worker trích đúng dòng đầu của file. bad=n: n câu trả lời đầu của mỗi worker trích sai."""
    def __init__(self, tokens=100, bad=0, usd=0):
        self.tokens, self.bad, self.usd, self.prompts = tokens, bad, usd, {}

    async def __call__(self, prompt, system, schema, cwd, tools="", timeout=60):
        if schema is triage.orchestrator.PLAN_SCHEMA:
            return reply({"subtasks": [{"source": s, "question": "q"} for s in ("log", "db", "config")]}, self.tokens, self.usd)
        if schema is triage.orchestrator.FINAL_SCHEMA:
            return reply({"cause": "ro_ri_ket_noi", "explanation": "", "used_workers": []}, self.tokens, self.usd)
        seen = self.prompts.setdefault(cwd.name, [])
        seen.append(prompt)
        await asyncio.sleep(0.01)
        f = cwd / QUOTES[cwd.name]
        line = next(x for x in f.read_text(encoding="utf-8").splitlines() if x.strip())
        quote = "không có dòng này" if len(seen) <= self.bad else line
        return reply({"cause": "ro_ri_ket_noi", "missing": "", "findings": [{"claim": "a", "file": f.name, "quote": quote}]}, self.tokens, self.usd)


def run(faults=None, budget=None, model=None):
    with gateway.Gateway(inject.SOURCES, faults) as gw:
        r = asyncio.run(triage.triage(INC, gw.url, budget or Budget(400_000, 60, 30), quiet, "t", ask=model or Model()))
        return r, gw


def call(faults, request, budget=None, real_sleep=False, **kw):
    """Gọi một tool qua gateway thật, không ngủ thật. Trả (kết quả hoặc lỗi, các lần chờ, gateway)."""
    waits = []

    async def sleep(s):
        waits.append(s)
        if real_sleep:
            await asyncio.sleep(s)

    method, path = request.split()
    with gateway.Gateway(inject.SOURCES, faults) as gw:
        fn = lambda: gateway.send(method, gw.url + path, {"a": 1} if method == "POST" else None, kw.get("key"), timeout=0.3)
        try:
            r = asyncio.run(call_with_retry(fn, "t", quiet, budget or Budget(0, 600, 20), side_effect=method == "POST", sleep=sleep, **kw))
        except ToolError as e:
            r = e
        return r, waits, gw


class RetryTest(unittest.TestCase):
    def test_transient_recovers_and_respects_retry_after(self):
        r, waits, _ = call({inject.DB: [{"status": 429, "retry_after": 0.2}] * 2}, inject.DB, real_sleep=True)
        self.assertIn("files", r)
        self.assertEqual(len(waits), 2)
        self.assertTrue(all(w >= 0.2 for w in waits))

    def test_transient_is_bounded(self):
        r, _, gw = call({inject.DB: [{"status": 503, "always": True}]}, inject.DB)
        self.assertEqual((r.kind, len(gw.requests)), ("transient", MAX_RETRIES + 1))

    def test_permanent_and_business_never_retry(self):
        for status, kind in ((400, "permanent"), (401, "permanent"), (403, "permanent"), (404, "tool_business"), (409, "tool_business")):
            r, waits, gw = call({inject.DB: [{"status": status, "always": True}]}, inject.DB)
            self.assertEqual((r.kind, len(gw.requests), waits), (kind, 1, []), status)

    def test_unknown_error_is_permanent(self):
        self.assertEqual(classify(KeyError("x")).kind, "permanent")

    def test_long_retry_after_gives_up(self):
        _, waits, gw = call({inject.DB: [{"status": 429, "retry_after": 120}]}, inject.DB)
        self.assertEqual((len(gw.requests), waits), (1, []))

    def test_backoff_grows_and_is_capped(self):
        self.assertEqual([backoff(n, rand=lambda: 1) for n in (1, 2, 3, 9)], [0.5, 1, 2, 8])
        self.assertEqual(backoff(1, rand=lambda: 0), 0.25)

    def test_side_effect_with_key_happens_once(self):
        r, _, gw = call({inject.TICKET: [{"hang": 1}]}, inject.TICKET, key="run:step")
        self.assertTrue(r["replayed"])
        self.assertEqual((len(gw.requests), len(gw.tickets)), (2, 1))

    def test_side_effect_without_key_is_not_repeated(self):
        r, _, gw = call({inject.TICKET: [{"hang": 1}]}, inject.TICKET)
        self.assertTrue(r.unclear)
        self.assertEqual((len(gw.requests), len(gw.tickets)), (1, 1))

    def test_side_effect_without_key_may_retry_429(self):
        _, _, gw = call({inject.TICKET: [{"status": 429}]}, inject.TICKET)
        self.assertEqual((len(gw.requests), len(gw.tickets)), (2, 1))


    def test_calling_before_retry_after_is_still_refused(self):
        r, _, gw = call({inject.DB: [{"status": 429, "retry_after": 20}]}, inject.DB)  # không ngủ thật nên luôn gọi sớm
        self.assertEqual((r.status, len(gw.requests)), (429, MAX_RETRIES + 1))

    def test_bad_retry_after_is_ignored(self):
        for raw in ("-5", "nan", "inf", "mai"):
            e = urllib.error.HTTPError("u", 429, "m", {"Retry-After": raw}, io.BytesIO(b""))
            self.assertIsNone(classify(e).retry_after, raw)

    def test_broken_reply_after_write_is_unclear(self):
        e = classify(json.JSONDecodeError("x", "", 0))
        self.assertEqual((e.kind, e.unclear), ("permanent", True))

    def test_later_clear_error_does_not_hide_unclear_write(self):
        r, _, gw = call({inject.TICKET: [{"hang": 1}, {"status": 403}]}, inject.TICKET, key="run:step")
        self.assertEqual((r.kind, r.unclear, len(gw.tickets)), ("permanent", True, 1))


class BudgetTest(unittest.TestCase):
    def test_reservation_stops_parallel_overshoot(self):
        b = Budget(100, 60, 30)
        b.reserve(60, "a")
        with self.assertRaises(BudgetExhausted):
            b.reserve(60, "b")
        b.settle(60, 30)
        b.reserve(60, "c")

    def test_unknown_usage_is_charged_in_full(self):
        b = Budget(100, 60, 30)
        b.reserve(60, "a")
        b.settle(60, None)
        self.assertEqual((b.tokens, b.reserved), (60, 0))

    def test_usd_cap_counts_reservations(self):
        b = Budget(1000, 60, 30, usd=0.10)
        b.reserve(1, "a", 0.06)
        with self.assertRaises(BudgetExhausted):
            b.reserve(1, "b", 0.06)
        self.assertTrue(b.exhausted.startswith("hết tiền"))
        b.settle(1, 1, 0.06, 0.04)
        b.reserve(1, "c", 0.06)  # vừa đúng trần thì vẫn được
        b.settle(1, None, 0.06, None)  # không biết số thật: tính đủ phần đã giữ
        self.assertEqual((b.used()["usd"], round(b.reserved_usd, 9)), (0.10, 0))

    def test_no_usd_cap_still_records_spend(self):
        b = Budget(1000, 60, 30)
        b.reserve(1, "a", 5)
        b.settle(1, 1, 5, 7)
        self.assertEqual((b.used()["usd"], b.exhausted), (7, None))

    def test_steps_and_seconds(self):
        b = Budget(0, 60, 1)
        b.step("a")
        self.assertRaises(BudgetExhausted, b.step, "b")
        now = [0]
        b = Budget(0, 10, 9, clock=lambda: now[0])
        self.assertRaises(BudgetExhausted, b.need_seconds, 11, "chờ")
        now[0] = 10
        self.assertRaises(BudgetExhausted, b.step, "c")


class TriageTest(unittest.TestCase):
    def test_403_stops_one_source_and_flags_human(self):
        r, gw = run({inject.DB: [{"status": 403, "always": True}]})
        self.assertEqual(sum(q["request"] == inject.DB for q in gw.requests), 1)
        self.assertEqual((r["status"], r["needs_human"], r["problems"][0]["status"]), ("ket_luan", True, 403))
        body = gw.tickets[0]["body"]
        self.assertEqual((body["needs_human"], body["sources_failed"]), (True, ["db"]))

    def test_budget_gone_after_unclear_write_is_reported(self):
        # 8 bước: plan, 3 lần đọc, 3 worker, tổng hợp; bước 9 là lần tạo ticket đầu, hết bước cho lần thử lại
        # 2.2 giây: đủ cho lần tạo đầu quá giờ (2 giây), không đủ để chờ backoff
        for seconds, steps in ((60, 9), (2.2, 30)):
            r, gw = run({inject.TICKET: [inject.HANG]}, budget=Budget(400_000, seconds, steps))
            self.assertEqual((r["status"], r["ticket"], len(gw.tickets)), ("budget_exhausted", None, 1))
            self.assertEqual([(p["tool"], p["unclear"], p["key"]) for p in r["problems"]],
                             [("create_ticket", True, "t:create_ticket")])

    def test_ticket_timeout_creates_one(self):
        r, gw = run({inject.TICKET: [inject.HANG]})
        self.assertEqual((len(gw.tickets), r["ticket"]["replayed"], r["needs_human"]), (1, True, False))

    def test_low_tokens_returns_partial_without_ticket(self):
        # plan tiêu 9k, hai worker giữ 50k, worker thứ ba hết chỗ; sau đó còn đủ chỗ để tổng hợp
        r, gw = run(budget=Budget(60_000, 60, 30), model=Model(tokens=9_000))
        self.assertEqual((r["status"], r["cause"], r["basis"]), ("budget_exhausted", "ro_ri_ket_noi", "bước tổng hợp"))
        self.assertEqual((len(r["partial"]["workers_done"]), len(r["partial"]["workers_missing"]), gw.tickets), (2, 1, []))

    def test_low_usd_returns_partial_without_ticket(self):
        # plan tiêu 0.03, hai worker giữ 0.12, worker thứ ba hết chỗ; sau đó còn đủ tiền để tổng hợp
        r, gw = run(budget=Budget(400_000, 60, 30, usd=0.16), model=Model(usd=0.03))
        self.assertEqual((r["status"], r["cause"], r["basis"]), ("budget_exhausted", "ro_ri_ket_noi", "bước tổng hợp"))
        self.assertTrue(r["budget"]["exhausted"].startswith("hết tiền"))
        self.assertEqual((len(r["partial"]["workers_done"]), len(r["partial"]["workers_missing"]), gw.tickets), (2, 1, []))

    def test_no_usd_for_final_falls_back_to_best_worker(self):
        # sau plan và hai worker đã tiêu 0.105, tổng hợp cần giữ 0.06 nên vượt trần 0.16
        r, gw = run(budget=Budget(400_000, 60, 30, usd=0.16), model=Model(usd=0.035))
        self.assertEqual((r["status"], r["cause"], gw.tickets), ("budget_exhausted", "ro_ri_ket_noi", []))
        self.assertIn("chưa tổng hợp", r["basis"])

    def test_no_room_for_final_falls_back_to_best_worker(self):
        r, _ = run(budget=Budget(60_000, 60, 30), model=Model(tokens=26_000))
        self.assertEqual((r["status"], r["cause"], r["ticket"]), ("budget_exhausted", "ro_ri_ket_noi", None))
        self.assertIn("chưa tổng hợp", r["basis"])

    def test_no_budget_at_all(self):
        r, gw = run(budget=Budget(0, 60, 30))
        self.assertEqual((r["status"], r["cause"], gw.requests), ("budget_exhausted", triage.workers.UNKNOWN, []))

    def test_bad_output_is_reprompted_with_error_and_bounded(self):
        m = Model(bad=1)
        run(model=m)
        self.assertEqual(len(m.prompts["db"]), 2)
        self.assertIn("không có dòng này", m.prompts["db"][1])
        m = Model(bad=99)
        run(model=m)
        self.assertEqual(len(m.prompts["db"]), triage.MAX_REPROMPTS + 1)


if __name__ == "__main__":
    unittest.main()

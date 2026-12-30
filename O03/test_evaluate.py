#!/usr/bin/env python3
"""Kiểm bước tổng hợp và vòng chấm–sửa bằng model giả, không gọi Claude: python3 test_evaluate.py"""
import asyncio
import unittest

import aggregate
import evaluate

RESULTS = [
    {"source": "log", "status": "ok", "data": {"cause": "timeout_qua_ngan", "missing": "xem cấu hình", "findings": [
        {"claim": "a", "file": "x.log", "quote": "q", "quote_ok": True},
        {"claim": "bịa", "file": "x.log", "quote": "z", "quote_ok": False}]}},
    {"source": "db", "status": "timeout", "data": None}]
ITEMS = aggregate.brief(RESULTS)


def draft(*sources):
    return {"cause": "timeout_qua_ngan",
            "sentences": [{"section": "su_viec", "text": f"câu {n}", "sources": s} for n, s in enumerate(sources, 1)]}


def verdict(score, unsupported=()):
    return {"unsupported": [{"n": n, "why": "không nói"} for n in unsupported],
            "scores": {k: score for k in evaluate.JUDGED}, "issues": ["sửa đi"]}


class Fake:
    """Trả lần lượt các bản viết và các lần chấm đã xếp sẵn. None là lần gọi lỗi."""
    def __init__(self, drafts, verdicts):
        self.queue = {"write": list(drafts), "judge": list(verdicts)}
        self.prompts = {"write": [], "judge": []}

    async def __call__(self, prompt, system, schema, cwd, tools="", timeout=60):
        kind = "write" if schema is aggregate.SCHEMA else "judge"
        self.prompts[kind].append(prompt)
        data = self.queue[kind].pop(0)
        return {"status": "ok" if data else "error", "error": None, "data": data}


def go(fake, **kw):
    return asyncio.run(evaluate.refine("thử", ITEMS, ask=fake, **kw))


OK = draft(["log:1"])


class SourceTest(unittest.TestCase):
    def test_bad_quote_and_dead_worker_give_no_source(self):
        self.assertEqual(aggregate.source_ids(ITEMS), {"log:1", "log:thieu"})
        self.assertNotIn("bịa", aggregate.as_text(ITEMS))

    def test_missing_unknown_and_mixed_sources_are_flagged(self):
        report = draft(["log:1"], [], ["log:9"], ["log:1", "db:1"])
        self.assertEqual(sorted(aggregate.check_sources(report, ITEMS)), [2, 3, 4])

    def test_flag_blocks_pass_even_with_high_score(self):
        report = draft(*[["log:1"]] * 9, [])
        g = evaluate.grade(report, ITEMS, verdict(1))
        self.assertGreaterEqual(g["score"], evaluate.THRESHOLD)
        self.assertFalse(g["passed"])

    def test_judge_flag_counts_and_out_of_range_is_ignored(self):
        g = evaluate.grade(draft(["log:1"], ["log:1"]), ITEMS, verdict(1, [2, 7]))
        self.assertEqual((list(g["flags"]), g["scores"]["nguon"]), ([2], 0.5))


class LoopTest(unittest.TestCase):
    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(evaluate.WEIGHTS.values()), 1)

    def test_pass_first_time_stops(self):
        fake = Fake([OK], [verdict(1)])
        r = go(fake)
        self.assertEqual((r["status"], r["stop"], len(fake.prompts["write"])), ("dat", "dat", 1))

    def test_hard_cap_while_score_keeps_rising(self):
        bad = [draft(*[["log:1"]] * k, []) for k in (1, 2, 3, 4, 5)]
        fake = Fake(bad, [verdict(1)] * 5)
        r = go(fake)
        self.assertEqual((r["stop"], r["status"], len(r["rounds"])), ("het_vong", "chua_dat", evaluate.MAX_ROUNDS))
        self.assertEqual(aggregate.check_sources(r["final"], ITEMS), {})

    def test_worse_revision_keeps_best(self):
        r = go(Fake([OK, OK], [verdict(0.5), verdict(0)]))
        self.assertEqual((r["stop"], r["best_round"], len(r["rounds"])), ("khong_tang", 1, 2))

    def test_clean_pass_beats_higher_score_with_flag(self):
        flagged = draft(*[["log:1"]] * 9, [])
        mixed = dict(verdict(1), scores=dict(verdict(1)["scores"], day_du=0.5))
        r = go(Fake([flagged, OK], [verdict(1), mixed]))
        self.assertGreater(r["rounds"][0]["score"], r["rounds"][1]["score"])
        self.assertEqual((r["status"], r["stop"], r["best_round"]), ("dat", "dat", 2))

    def test_no_cause_sentence_left_means_no_conclusion(self):
        r = go(Fake([draft([]), None], [verdict(1)]))
        self.assertEqual((r["final"]["sentences"], r["final"]["cause"]), ([], "khong_du_bang_chung"))

    def test_revision_gets_flags_and_issues_but_judge_does_not_see_them(self):
        fake = Fake([draft([]), OK], [verdict(0.5), verdict(1)])
        r = go(fake)
        self.assertEqual(r["status"], "dat")
        self.assertIn("Câu 1: không có nguồn", fake.prompts["write"][1])
        self.assertIn("sửa đi", fake.prompts["write"][1])
        self.assertNotIn("sửa đi", fake.prompts["judge"][1])

    def test_given_first_draft_is_judged_without_writing(self):
        fake = Fake([], [verdict(1)])
        go(fake, first=OK)
        self.assertEqual(fake.prompts["write"], [])

    def test_failed_calls(self):
        self.assertEqual(go(Fake([None], []))["status"], "loi")
        r = go(Fake([draft(["log:1"], [])], [None]))
        self.assertEqual((r["status"], len(r["final"]["sentences"])), ("chua_cham", 1))
        r = go(Fake([OK, None], [verdict(0.5)]))
        self.assertEqual((r["status"], r["stop"], r["best_round"]), ("chua_dat", "loi_viet", 1))


if __name__ == "__main__":
    unittest.main()

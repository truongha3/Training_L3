#!/usr/bin/env python3
"""Kiểm phần hiệu chỉnh, không gọi Claude: python3 test_calibrate.py"""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import calibrate
import evaluate

CARDS, KEY = calibrate.make()


def scores(model, n=36):
    return {c["id"]: {"unsupported": [], "scores": {k: 1 for k in evaluate.JUDGED}, "issues": [], "models": [model]} for c in CARDS[:n]}


class CalibrateTest(unittest.TestCase):
    def test_set_size_and_no_leak(self):
        self.assertEqual((len(CARDS), len({c["id"] for c in CARDS})), (36, 36))
        self.assertTrue(all(set(c) == {"id", "ticket", "items", "report"} for c in CARDS))
        self.assertEqual(calibrate.make(), (CARDS, KEY))  # chạy lại ra đúng bộ cũ

    def test_every_variant_changes_the_report(self):
        base = {KEY[c["id"]]["incident"]: c["report"] for c in CARDS if KEY[c["id"]]["variant"] == "goc"}
        for c in CARDS:
            k = KEY[c["id"]]
            self.assertEqual(c["report"] == base[k["incident"]], k["variant"] == "goc", k)

    def test_kappa(self):
        self.assertEqual(calibrate.kappa([(0, 0), (1, 1)], [0, 1]), 1)
        self.assertEqual(calibrate.kappa([(0, 1), (1, 0)], [0, 1]), -1)
        self.assertIsNone(calibrate.kappa([(1, 1)], [0, 1]))

    def compare(self, ref):
        with tempfile.TemporaryDirectory() as tmp:
            cal = Path(tmp) / "calibration"
            cal.mkdir()
            for name, data in (("cards", CARDS), ("key", KEY), ("evaluator", scores("a")), ("reference", ref)):
                calibrate.save(cal / f"{name}.json", data)
            with mock.patch.multiple(calibrate, CAL=cal, HERE=Path(tmp)), contextlib.redirect_stdout(io.StringIO()):
                calibrate.compare()
            return (Path(tmp) / "CALIBRATION.md").read_text(encoding="utf-8")

    def test_report_names_both_models(self):
        md = self.compare(scores("b"))
        self.assertIn("Evaluator: a. Tham chiếu: b.", md)
        self.assertIn("do model khác chấm", md)

    def test_incomplete_or_same_model_is_refused(self):
        for ref in (scores("b", 35), scores("a")):
            with self.assertRaises(SystemExit):
                self.compare(ref)


if __name__ == "__main__":
    unittest.main()

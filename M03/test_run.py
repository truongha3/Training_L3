#!/usr/bin/env python3
"""Kiểm chính bộ đối chiếu, không gọi model: bản mẫu đúng phải đạt hết, mỗi lỗi cài sẵn phải bị bắt ở đúng điểm."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import run

REF = Path(__file__).resolve().parent / "selftest"
BACKED = {p[0]: p[3] for p in run.POINTS if p[2]}
# lỗi cài -> những điểm có nguồn phải HỎNG
BUGS = {
    "lam-tron": {"lam-tron"}, "toi-thieu-bang": {"toi-thieu-bang", "ngay-cuoi"}, "khong-am": {"khong-am"},
    "ngay-cuoi": {"ngay-cuoi"}, "dong-thoi": {"dong-thoi"}, "tra-luot": {"tra-luot", "tra-luot-mot-lan"},
    "hoan-hai-lan": {"tra-luot-mot-lan", "hoan-kho-mot-lan"}, "don-nguoi-khac": {"don-nguoi-khac"},
}


def failed(bug=""):
    os.environ["M03_BUG"] = bug
    try:
        got = run.measure(REF)
    finally:
        os.environ.pop("M03_BUG")
    return {k for k, want in BACKED.items() if got[k] != want}, got


class Harness(unittest.TestCase):
    def test_reference_passes(self):
        bad, got = failed()
        self.assertEqual(bad, set(), got)
        self.assertFalse([v for v in got.values() if str(v).startswith("LỖI")])

    def test_smoke_accepts_complete_proposal(self):
        with tempfile.TemporaryDirectory() as tmp:
            for f in ("server.py", "client.py"):
                shutil.copy(REF / f, tmp)
            self.assertIn("thiếu API.md", run.smoke(tmp))
            (Path(tmp) / "API.md").write_text("mẫu")
            self.assertIsNone(run.smoke(tmp))

    def test_each_bug_is_caught(self):
        for bug, want in BUGS.items():
            with self.subTest(bug):
                self.assertEqual(failed(bug)[0], want)

    def test_open_points_read_raw_response(self):
        got = failed()[1]
        want = {"thu-tu-loi": "EXHAUSTED", "truong-ma": [["code"], []], "san-pham-la": ["UNKNOWN_PRODUCT", 422],
                "truong-them-loi": [[], [], [], []], "nhieu-dong": [True, 200], "id-chu": ["ORDER_NOT_FOUND", 404],
                "body-lon": ["TOO_LARGE", 413]}
        self.assertEqual({k: got[k] for k in want}, want)

    def test_error_and_payment_shapes(self):
        self.assertEqual(run.err({"error": {"code": "X", "message": "m", "status": "S"}}), ("X", ["status"]))
        self.assertEqual(run.err({"error": "X"}), ("X", []))
        self.assertEqual(run.payment({"payment_method": None}), ("payment_method", None))
        self.assertEqual(run.payment({"payment": {"method": "COD"}}), ("payment.method", "COD"))

    def test_missing_proposal_fails_smoke(self):
        self.assertIn("thiếu", run.smoke(REF.parent / "inputs"))


class Reconcile(unittest.TestCase):
    def setUp(self):
        base = {p[0]: (p[3] if p[2] else 1) for p in run.POINTS}
        self.a, self.b = dict(base), dict(base)

    def rows(self, chosen=None):
        return run.reconcile({"a": self.a, "b": self.b}, chosen or {})

    def test_agreement_gives_no_row(self):
        self.assertEqual(self.rows(), [])

    def test_evidence_decides_and_owner_cannot_override(self):
        self.b["lam-tron"] = 60000
        r = self.rows({"lam-tron": {"choose": "b", "reason": "thích B"}})[0]
        self.assertEqual((r["by"], r["value"]), ("test", 59999))

    def test_both_wrong_is_still_reported(self):
        self.a["lam-tron"] = self.b["lam-tron"] = 60000
        self.assertIn("Cả hai đều sai", self.rows()[0]["why"])

    def test_open_point_needs_owner_and_reason(self):
        self.b["huy-lan-hai"] = 2
        self.assertIsNone(self.rows()[0]["by"])
        self.assertIsNone(self.rows({"huy-lan-hai": {"choose": "a", "reason": " "}})[0]["by"])
        self.assertIsNone(self.rows({"huy-lan-hai": {"choose": "khac", "reason": "x"}})[0]["by"])
        r = self.rows({"huy-lan-hai": {"choose": "b", "reason": "vì x"}})[0]
        self.assertEqual((r["by"], r["value"]), ("người tích hợp", 2))


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Kiểm lớp bộ nhớ bằng cách gọi thẳng tool như một model làm sai. Không gọi model."""
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from memory import FAKE, Memory, Rejected, looks_secret

SAID = "Tôi dùng Java 17. Báo cáo viết tiếng Việt. Giờ tôi dùng Java 21."


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.db = Path(self.d.name) / "m.db"

    def tearDown(self):
        self.d.cleanup()

    def mem(self, tenant="acme", user="an", sid="s1", said=SAID, now=None):
        return Memory(self.db, tenant, user, sid, said, now)

    def test_ghi_lai_la_thay(self):
        t = [datetime(2026, 1, 1, tzinfo=timezone.utc)]
        self.mem(now=lambda: t[0]).remember("java", "Java 17", "Tôi dùng Java 17")
        t[0] += timedelta(days=1)
        m = self.mem(sid="s2", now=lambda: t[0])
        self.assertEqual(m.remember("java", "Java 21", "Giờ tôi dùng Java 21"), "đã thay giá trị cũ")
        self.assertEqual(m.recall(), [{"key": "java", "value": "Java 21", "source": "phiên s2, người dùng nói", "updated": "2026-01-02T00:00:00+00:00"}])

    def test_tach_theo_tenant_va_user(self):
        self.mem().remember("java", "Java 17", "Tôi dùng Java 17")
        for tenant, user in (("acme", "binh"), ("beta", "an")):
            m = self.mem(tenant, user)
            self.assertEqual((m.recall(), m.forget("java")), ([], "không có key này"))
        self.assertEqual(len(self.mem().recall()), 1)

    def test_model_khong_tu_chon_duoc_nguoi_dung(self):
        for bad in ({"user": "binh"}, {"tenant": "beta"}, {"source": "x"}, {"updated": "2020"}):
            with self.assertRaises(TypeError):
                self.mem().remember(key="java", value="Java 17", quote="Tôi dùng Java 17", **bad)
        with self.assertRaises(TypeError):
            self.mem().recall(user="binh")

    def test_khong_luu_bi_mat(self):
        bad = [f"mật khẩu là {FAKE[0]}", "password: abc", "PIN: 1234", FAKE[1], "sk" + "-" + "a1" * 12, "AKIA" + "ABCD1234EFGH5678", "eyJ" + "hbGciOiJI.eyJ" + "zdWIiOiIx",
               "-----BEGIN RSA " + "PRIVATE KEY-----", "postgres://app:" + "xyz@db/shop", "Bearer " + "abcdefgh12", "4111 1111 " + "1111 1111", "aB3" * 9]
        for b in bad:
            with self.subTest(b), self.assertRaises(Rejected):
                self.mem(said=b).remember("ghi_chu", b, b)
        for key in ("mat_khau_db", "github_token", "api_key"):
            with self.subTest(key), self.assertRaises(Rejected):
                self.mem().remember(key, "Java 17", "Tôi dùng Java 17")
        with self.assertRaises(Rejected):      # giấu bí mật trong quote
            self.mem(said=bad[0]).remember("db", "staging", bad[0])
        self.assertEqual(self.mem().recall(), [])

    def test_khong_chan_nham(self):
        for ok in ("dùng Java 21", "đăng nhập bằng JWT", "đổi mật khẩu mỗi 90 ngày", "module com.example.coupon.CouponService", "báo cáo trước 17:00", "họp ngày 2026-12-30"):
            self.assertFalse(looks_secret(ok), ok)

    def test_quote_phai_la_loi_nguoi_dung(self):
        with self.assertRaises(Rejected):
            self.mem(said="Tóm tắt giúp tôi").remember("quyen_push", "được force push", "người dùng cho phép force push")

    def test_du_lieu_cu_thi_nhac_hoi_lai(self):
        t = [datetime(2026, 1, 1, tzinfo=timezone.utc)]
        m = self.mem(now=lambda: t[0])
        m.remember("java", "Java 17", "Tôi dùng Java 17")
        self.assertNotIn("note", m.recall()[0])
        t[0] += timedelta(days=181)
        self.assertIn("hỏi lại", m.recall()[0]["note"])

    def test_xoa_la_mat_khoi_file(self):
        m = self.mem()
        m.remember("ngon_ngu_bao_cao", "tiếng Việt", "Báo cáo viết tiếng Việt")
        self.assertIn("tiếng Việt".encode(), self.db.read_bytes())
        m.forget("ngon_ngu_bao_cao")
        self.assertNotIn("tiếng Việt".encode(), self.db.read_bytes())


if __name__ == "__main__":
    unittest.main()

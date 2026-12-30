#!/usr/bin/env python3
"""Kiểm luật ngân sách bằng model giả. Không gọi model."""
import tempfile
import unittest
from pathlib import Path

from budget import BUDGET, RESULT_CAP, TOOLS, Context, guess


def fake(system, blocks, model, timeout):
    n = 1200 + sum(map(guess, blocks))
    return {"api_stop": "end_turn", "text": "tóm tắt", "cost": 0, "fresh": n, "write": 0, "read": 0, "out": 1, "context": n, "api_calls": 1}


def talk(turns, chars):
    """Hội thoại dài dần: mỗi lượt một lời gọi tool và một kết quả."""
    ms = [{"role": "user", "text": "ĐỀ BÀI"}]
    for i in range(turns):
        yield list(ms)
        ms += [{"role": "assistant", "text": f"gọi {i}"}, {"role": "tool", "text": f"kq{i} " + "x" * chars, "name": "read_file"}]
    yield list(ms)


class T(unittest.TestCase):
    def drive(self, turns, chars, budget=BUDGET):
        ctx, sent = Context(budget, call=fake), []
        for ms in talk(turns, chars):
            ctx.view(ms)
            ctx.caller("system", "", "m", 1)
            sent.append(ctx.blocks)
        return ctx, sent

    def test_khong_bao_gio_vuot(self):
        for chars in (300, 3000, 9000, 40_000):
            with self.subTest(chars):
                ctx, _ = self.drive(30, chars)
                self.assertLessEqual(max(c["input"] for c in ctx.calls), BUDGET)

    def test_khong_ngan_sach_thi_giu_het(self):
        ctx, sent = self.drive(10, 3000, None)
        self.assertEqual((ctx.events, len(sent[-1])), ([], 21))
        self.assertGreater(ctx.calls[-1]["input"], BUDGET)

    def test_chua_toi_nguong_thi_khong_dung_gi(self):
        self.assertEqual(self.drive(3, 300)[0].events, [])

    def test_bo_ket_qua_cu_truoc_roi_moi_nen(self):
        ctx, _ = self.drive(30, 5500)
        kinds = [e["kind"] for e in ctx.events]
        self.assertEqual(kinds[0], "bỏ kết quả cũ")
        self.assertIn("nén", kinds)
        for e in ctx.events:
            self.assertGreaterEqual(e["before"], {"bỏ kết quả cũ": 0.6, "nén": 0.75, "cắt bớt": 0.95}[e["kind"]] * BUDGET)

    def test_giu_de_bai_va_ket_qua_moi_nhat(self):
        _, sent = self.drive(30, 3000)
        for n, blocks in enumerate(sent):
            self.assertIn("ĐỀ BÀI", blocks[0])
            if n:
                self.assertIn(f"kq{n - 1} ", blocks[-1])

    def test_nen_tu_noi_dung_goc(self):
        seen = []

        def spy(system, blocks, model, timeout):
            if "nén hội thoại" in system:
                seen.append("\n".join(blocks))
            return fake(system, blocks, model, timeout)
        ctx = Context(BUDGET, call=spy)
        for ms in talk(12, 5500):
            ctx.view(ms)
            ctx.caller("system", "", "m", 1)
        self.assertTrue(seen)
        self.assertIn("kq0 xxx", seen[0])       # kết quả đã bỏ khỏi ngữ cảnh vẫn có mặt khi tóm tắt
        self.assertNotIn("[đã bỏ", seen[0])

    def test_doc_file_dai_theo_trang(self):
        with tempfile.TemporaryDirectory() as d:
            lines = [f"dòng {i}" for i in range(2000)]
            (Path(d) / "a.txt").write_text("\n".join(lines))
            got, at = [], 1
            while at:
                t = TOOLS["read_file"][0](d, 1, path="a.txt", from_line=at)
                self.assertLessEqual(len(t), RESULT_CAP)
                body, _, more = t.partition("\n[còn ")
                got += body.split("\n")
                at = int(more.split("from_line=")[1].split(",")[0]) if more else 0
            self.assertEqual(got, lines)

    def test_giua_hai_lan_don_thi_chi_noi_them(self):
        ctx, sent = self.drive(30, 1500)
        touched = {e["turn"] for e in ctx.events}
        same = [sent[i + 1][:len(sent[i])] == sent[i] for i in range(len(sent) - 1) if i + 2 not in touched]
        self.assertTrue(all(same) and len(same) > len(touched))


if __name__ == "__main__":
    unittest.main()

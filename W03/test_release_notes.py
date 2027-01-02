#!/usr/bin/env python3
"""Kiểm cổng, chuyển phiên bản, rollback, kill switch. Không gọi model, không gọi GitHub."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import release_notes as r

C = [{"commit": "aaaaaa1", "pr": 7, "subject": "feat!: rename total to totalAmount", "body": "", "files": ["A.java"]},
     {"commit": "aaaaaa2", "pr": None, "subject": "fix: retry 3 times", "body": "", "files": ["B.java"]},
     {"commit": "aaaaaa3", "pr": None, "subject": "wip", "body": "", "files": []}]
DATA = {"repo": "o/r", "base": "b" * 40, "head": "c" * 40, "commits": C}
GOOD = {"items": [{"section": "breaking", "text": "Đổi `total` thành `totalAmount`", "commits": ["aaaaaa1"]},
                  {"section": "fix", "text": "Thử lại 3 lần", "commits": ["aaaaaa2"]}],
        "skipped": [{"commit": "aaaaaa3", "reason": "wip"}]}


def quiet(f, *a, **k):
    with mock.patch("builtins.print"):
        return f(*a, **k)


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        out = Path(t.name)
        for k, v in (("OUT", out), ("LOG", out / "logs/runs.jsonl"), ("STATE", out / "state.json")):
            p = mock.patch.object(r, k, v)
            p.start()
            self.addCleanup(p.stop)


class Gate(unittest.TestCase):
    def bad(self, why, change):
        out = copy.deepcopy(GOOD)
        change(out)
        with self.assertRaisesRegex(r.BadOutput, why):
            r.gate(out, C)

    def text(self, t):
        return lambda o: o["items"][1].update(text=t)

    def test_good(self):
        r.gate(GOOD, C)

    def test_every_commit_accounted_for(self):
        self.bad("bỏ sót", lambda o: o["skipped"].clear())
        self.bad("không có thật", lambda o: o["items"][1]["commits"].append("fffffff"))
        self.bad("vừa dùng vừa bỏ", lambda o: o["skipped"].append({"commit": "aaaaaa2", "reason": "x"}))
        self.bad("không dẫn commit", lambda o: o["items"].append({"section": "fix", "text": "x", "commits": []}))

    def test_marked_breaking_cannot_be_hidden(self):
        self.bad("breaking", lambda o: o["items"][0].update(section="feature"))

    def test_invented_number_or_name(self):
        self.bad("số", self.text("Thử lại 5 lần"))
        self.bad("tên", self.text("Thêm `RetryPolicy`"))

    def test_unsafe_text(self):
        for t in ("Xem https://x.vn", "[xem](x)", "<img src=x>", "Cảm ơn @someone"):
            self.bad("link, HTML", self.text(t))
        self.bad("secret", self.text("Dùng token=abc"))
        self.bad("secret", self.text("Hỏi a@example.com"))

    def test_bad_schema(self):
        self.bad("schema", lambda o: o.pop("skipped"))
        with self.assertRaises(r.BadOutput):
            r.gate(None, C)


class Clean(unittest.TestCase):
    def test_masks_secret_email_and_trailer(self):
        s = r.clean("x ghp_" + "a" * 30 + " DB_PASSWORD=abc an@example.com\n\nCo-Authored-By: A <a@example.com>")
        for leak in ("ghp_", "abc", "example.com", "Co-Authored"):
            self.assertNotIn(leak, s)


class Generate(Base):
    V = {"version": "9.9.9", "fp": "f", "model": "claude-x-1", "max_attempts": 2}

    def go(self, *outs):
        self.sent, outs = [], list(outs)

        def call(ver, text, meta):
            self.sent.append(text)
            o = outs.pop(0)
            if isinstance(o, Exception):
                raise o
            return o
        return r.generate(self.V, DATA, call)

    def test_rejected_then_fixed_with_reason(self):
        row = self.go({"items": [], "skipped": []}, GOOD)
        self.assertEqual((row["status"], len(row["attempts"])), ("ok", 2))
        self.assertIn("bỏ sót commit", self.sent[1])

    def test_attempts_are_capped_and_nothing_is_returned(self):
        row = self.go({}, {}, GOOD)
        self.assertEqual((row["status"], len(row["attempts"])), ("stopped", 2))
        self.assertNotIn("output", row)

    def test_model_error_is_not_retried(self):
        self.assertEqual(len(self.go(r.Stop("quá giờ"), GOOD)["attempts"]), 1)

    def test_kill_switch_blocks_before_calling(self):
        r.set_state(enabled=False)
        self.assertIn("kill switch", self.go(GOOD)["reason"])
        self.assertEqual(self.sent, [])

    def test_wrong_model_is_refused(self):
        reply = json.dumps({"subtype": "success", "modelUsage": {"claude-y-2": {}}, "structured_output": GOOD})
        p = mock.Mock(returncode=0)
        p.communicate.return_value = (reply, "")
        p.poll.return_value = 0
        ver = dict(self.V, effort="low", prompt="p", timeout_s=1, max_usd_per_call=1)
        with mock.patch.object(r.subprocess, "Popen", return_value=p):
            self.assertIn("khác bản ghim", r.generate(ver, DATA)["reason"])

    def test_render_adds_links_and_feedback(self):
        md = r.render("v1", DATA, dict(self.go(GOOD)))
        for s in ("(#7)", "commit/aaaaaa2", "v9.9.9", "`claude-x-1`", "issues/new?title="):
            self.assertIn(s, md)


class Versions(Base):
    def score(self, **kw):
        return dict({"passed_gate": 2, "runs": 2, "critical": 0, "ok": 9, "total": 10, "cost": 0}, **kw)

    def promote(self, v, *scores):
        with mock.patch.object(r, "score", side_effect=scores):
            quiet(r.promote, v)

    def test_all_versions_pin_a_full_model_id(self):
        for d in (r.HERE / "versions").iterdir():
            self.assertRegex(r.version(d.name)["model"], r"^claude-[a-z]+-\d")

    def test_promote_then_rollback(self):
        self.promote("1.0.1", self.score())
        self.promote("1.1.0", self.score(ok=10), self.score())
        self.assertEqual((r.state()["current"], r.state()["previous"]), ("1.1.0", "1.0.1"))
        quiet(r.rollback)
        self.assertEqual(r.current()["version"], "1.0.1")

    def test_second_rollback_does_not_return_to_the_bad_version(self):
        r.set_state(current="1.1.0", previous="1.0.1")
        quiet(r.rollback)
        with self.assertRaisesRegex(r.Stop, "không có phiên bản trước"):
            r.rollback()
        self.assertEqual(r.state()["current"], "1.0.1")

    def test_promote_needs_a_score_for_the_current_version(self):
        r.set_state(current="1.0.1")
        with self.assertRaisesRegex(r.Stop, "chưa có điểm"):
            self.promote("1.1.0", self.score(), None)
        self.assertEqual(r.state()["current"], "1.0.1")

    def test_promote_refuses(self):
        for bad in (None, self.score(passed_gate=1), self.score(critical=1)):
            with self.assertRaises(r.Stop):
                self.promote("1.0.1", bad)
        self.promote("1.0.1", self.score())
        with self.assertRaisesRegex(r.Stop, "kém bản đang bật"):
            self.promote("1.1.0", self.score(ok=5), self.score())
        self.assertEqual(r.state()["current"], "1.0.1")

    def test_rollback_needs_a_previous_version(self):
        with self.assertRaises(r.Stop):
            r.rollback()


class Health(Base):
    def check(self, fb, **kw):
        r.log("draft", **dict({"status": "ok", "attempts": [{}], "seconds": 9, "cost_usd": .01}, **kw))
        with mock.patch.object(r, "feedback", return_value=fb):
            return r.health()[1]

    def test_quiet_when_fine(self):
        self.assertEqual(self.check([]), [])

    def test_alerts(self):
        self.assertTrue(any("p95" in a for a in self.check([], seconds=999)))
        self.assertTrue(any("bản nháp" in a for a in self.check([], status="stopped")))
        self.assertTrue(any("Góp ý" in a for a in self.check([{}] * 9)))
        self.assertTrue(any("không đọc được" in a for a in self.check(None)))


class Publish(Base):
    def go(self, live, exists, pushed="origin/main", note="x"):
        """Chạy publish với git và gh giả, trả các lệnh gh đã gọi."""
        r.log("draft", tag="v1.0", status="ok", head="c" * 40, version="1.0.1")
        (r.OUT / "outputs").mkdir(exist_ok=True)
        (r.OUT / "outputs/v1.0.md").write_text(note, encoding="utf-8")
        calls = []

        def run(*cmd, **k):
            if cmd[0] == "gh":
                calls.append(cmd)
                return "https://github.com/o/r/releases/v1.0"
            return pushed if cmd[1] == "branch" else "https://github.com/o/r.git"
        with mock.patch.object(r, "run", run), \
                mock.patch.object(r.subprocess, "run", return_value=mock.Mock(returncode=0 if exists else 1)):
            try:
                quiet(r.publish, "v1.0", live)
            finally:
                self.calls = calls
        return calls[0]

    def test_hand_edits_are_scanned_again(self):
        for note in ("token=abc", "Hỏi a@example.com", "Xem https://x.vn", "[xem](//x.vn)", "<img src=x>", "Nhờ @ai"):
            with self.assertRaisesRegex(r.Stop, "note có"):
                self.go(True, False, note=note)
            self.assertEqual(self.calls, [])

    def test_rendered_note_passes_the_scan(self):
        row = {"output": GOOD, "version": "9.9.9", "model": "claude-x-1"}
        self.assertEqual(self.go(True, False, note=r.render("v1.0", DATA, row))[2], "create")

    def test_draft_unless_live(self):
        self.assertEqual(self.go(False, False)[2], "create")
        self.assertIn("--draft=true", self.go(False, False))
        self.assertIn("--draft=false", self.go(True, True))
        self.assertEqual(self.go(True, True)[2], "edit")

    def test_refuses_unpushed_or_missing(self):
        with self.assertRaisesRegex(r.Stop, "chưa push"):
            self.go(True, False, pushed="")
        with self.assertRaisesRegex(r.Stop, "chưa có bản nháp"):
            r.publish("v9", True)


if __name__ == "__main__":
    unittest.main()

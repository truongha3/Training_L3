"""Kiểm trace.py bằng log tự dựng, không gọi Claude: python3 -m unittest test_trace"""
import unittest

import trace as T

S = "deploy-shop"
SCRIPT = "bash <WS>/.claude/skills/deploy-shop/scripts/deploy.sh 'staging'"


def init(*skills):
    return {"type": "system", "subtype": "init", "skills": list(skills)}


def use(name, **args):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": name, "name": name, "input": args}]}}


def result(tid, error=False):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "is_error": error}]}}


BODY = {"type": "user", "message": {"content": [
    {"type": "text", "text": "Base directory for this skill: <WS>/.claude/skills/deploy-shop\n\n# Deploy"}]}}


def end(*denied):
    return {"type": "result", "permission_denials": [{"tool_use_id": d} for d in denied]}


def ctx(*skills):
    rows = "".join("| %s | Project | ~120 |\n" % s for s in skills)
    return [(1, {"type": "result", "result": "| Skills | 2k |\n### Skills\n\n" + rows})]


def verdict(*events, context=None, label=None):
    return T.trace(list(enumerate(events, 1)), S, context, label)


class TraceTest(unittest.TestCase):
    def test_full_chain_reports_lines(self):
        t = verdict(init(S), use("Skill", skill=S), BODY, use("Bash", command=SCRIPT), result("Bash"), end(), context=ctx(S))
        self.assertEqual((t["verdict"], t["selected"], t["loaded"], t["files"][0]["line"]), (T.OK, 2, 3, 4))

    def test_not_found(self):
        self.assertEqual(verdict(init("x"), end())["verdict"], T.NOT_FOUND)

    def test_found_but_hidden_from_model(self):
        self.assertEqual(verdict(init(S), end(), context=ctx("x"))["verdict"], T.NOT_OFFERED)

    def test_other_skill_selected(self):
        self.assertEqual(verdict(init(S, "x"), use("Skill", skill="x"), end(), context=ctx(S))["verdict"], T.NOT_SELECTED)

    def test_script_run_without_loading_is_not_level_3(self):
        t = verdict(init(S), use("Bash", command=SCRIPT), result("Bash"), end(), context=ctx(S))
        self.assertEqual((t["verdict"], t["files"], len(t["outside"])), (T.NOT_SELECTED, [], 1))

    def test_selected_but_not_loaded(self):
        self.assertEqual(verdict(init(S), use("Skill", skill=S), result("Skill", True), end())["verdict"], T.NOT_LOADED)

    def test_denied_differs_from_failed(self):
        head = (init(S), use("Skill", skill=S), BODY, use("Bash", command=SCRIPT), result("Bash", True))
        self.assertEqual(verdict(*head, end("Bash"))["verdict"], T.BLOCKED)
        self.assertEqual(verdict(*head, end())["verdict"], T.FAILED)

    def test_reading_script_does_not_hide_denied_run(self):
        t = verdict(init(S), use("Skill", skill=S), BODY, use("Read", file_path="<WS>/.claude/skills/deploy-shop/scripts/deploy.sh"),
                    use("Bash", command=SCRIPT), result("Bash", True), end("Bash"))
        self.assertEqual((t["verdict"], [c["action"] for c in t["files"]]), (T.BLOCKED, ["đọc", "chạy"]))

    def test_one_command_touching_many_files(self):
        t = verdict(init(S), use("Bash", command="cat .claude/skills/deploy-shop/SKILL.md; " + SCRIPT), end())
        self.assertEqual([(c["action"], c["file"]) for c in t["outside"]], [("đọc", "SKILL.md"), ("chạy", "scripts/deploy.sh")])

    def test_context_uses_frontmatter_name(self):
        self.assertTrue(verdict(init(S), end(), context=ctx("ship-shop"), label="ship-shop")["offered"])
        self.assertFalse(verdict(init(S), end(), context=ctx("ship-shop"))["offered"])

    def test_body_only(self):
        self.assertEqual(verdict(init(S), use("Skill", skill=S), BODY, end())["verdict"], T.BODY_ONLY)

    def test_wildcard_read_is_seen(self):
        t = verdict(init(S), use("Bash", command="ls .claude/skills/deploy-shop/scripts; cat .claude/skills/deploy-shop/*.md; "
                                 "cat .claude/skills/deploy-shop/scripts/*"), end())
        self.assertEqual([(c["action"], c["file"]) for c in t["outside"]], [("đọc", "*.md"), ("đọc", "scripts/*")])

    def test_loaded_without_model_choosing(self):
        t = verdict(init(S), BODY, use("Bash", command=SCRIPT), result("Bash"), end(), context=ctx("x"))
        self.assertEqual((t["verdict"], t["selected"], t["loaded"]), (T.OK, None, 2))

    def test_reading_script_is_not_running_it(self):
        read = use("Read", file_path="<WS>/.claude/skills/deploy-shop/scripts/deploy.sh")
        head = (init(S), use("Skill", skill=S), BODY, read, result("Read"))
        self.assertEqual(verdict(*head, end())["verdict"], T.SCRIPT_NOT_RUN)
        self.assertEqual(verdict(*head, use("Bash", command=SCRIPT), result("Bash"), end())["verdict"], T.OK)

    def test_rereading_skill_md_is_not_level_3(self):
        t = verdict(init(S), use("Skill", skill=S), BODY, use("Read", file_path="<WS>/.claude/skills/deploy-shop/SKILL.md"), end())
        self.assertEqual(t["verdict"], T.BODY_ONLY)

    def test_log_without_init_is_rejected(self):
        with self.assertRaises(ValueError):
            verdict(end())


if __name__ == "__main__":
    unittest.main()

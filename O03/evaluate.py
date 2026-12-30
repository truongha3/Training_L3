"""Chấm báo cáo theo rubric.md và vòng chấm–sửa có trần. Người chấm là lần gọi riêng, không thấy prompt của bên viết."""
import json
import re
import tempfile
from pathlib import Path

import aggregate
import llm

MAX_ROUNDS = 3  # trần cứng: nhiều nhất 3 bản được chấm (bản đầu và 2 lần sửa)
RUBRIC = (Path(__file__).resolve().parent / "rubric.md").read_text(encoding="utf-8")
WEIGHTS = {k: float(w) for k, w in re.findall(r"^\| `(\w+)` \| ([\d.]+) \|", RUBRIC, re.M)}
THRESHOLD = float(re.search(r"^Ngưỡng đạt: ([\d.]+)", RUBRIC, re.M).group(1))
JUDGED = [k for k in WEIGHTS if k != "nguon"]  # nguon do code tính

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["unsupported", "scores", "issues"],
    "properties": {
        "unsupported": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["n", "why"],
            "properties": {"n": {"type": "integer"}, "why": {"type": "string"}}}},
        "scores": {"type": "object", "additionalProperties": False, "required": JUDGED,
                   "properties": {k: {"type": "number", "enum": [0, 0.5, 1]} for k in JUDGED}},
        "issues": {"type": "array", "items": {"type": "string"}}}}
SYSTEM = (
    "Bạn là người chấm độc lập báo cáo sự cố. Bạn không viết báo cáo này và không cần bênh nó. "
    "Bạn có output của các worker và báo cáo, mỗi câu có số thứ tự n và mã nguồn.\n"
    "1. Với từng câu, đọc đúng các phát hiện mà câu dẫn. Câu nêu sự việc, số liệu hay kết luận mà các phát hiện đó không nói "
    "và cũng không suy ra trực tiếp được thì đưa vào unsupported. Đề xuất hành động là hợp lệ nếu nó xử lý phát hiện được dẫn "
    "và không kèm sự việc mới.\n"
    "2. Chấm các tiêu chí trong scores theo rubric. Tiêu chí nguon do code tính, bạn không chấm.\n"
    "3. issues: việc cần sửa, mỗi mục một việc cụ thể cho tiêu chí dưới 1 điểm. Không có gì cần sửa thì để trống. "
    f"Không đòi thêm thông tin mà worker không có.\n\n{RUBRIC}")


async def judge(ticket, items, report, cwd, ask=llm.ask):
    numbered = {"cause": report["cause"], "sentences": [dict({"n": n}, **s) for n, s in enumerate(report["sentences"], 1)]}
    return await ask(f"Sự cố: {ticket}\n\n{aggregate.as_text(items)}\n\nBáo cáo cần chấm:\n"
                     + json.dumps(numbered, ensure_ascii=False, indent=1), SYSTEM, SCHEMA, cwd=cwd)


def grade(report, items, verdict):
    """Gộp cờ của code và của người chấm, tính điểm. Model không tự cộng điểm."""
    total = len(report["sentences"])
    code = aggregate.check_sources(report, items)
    judged = {u["n"]: u["why"] for u in verdict["unsupported"] if 1 <= u["n"] <= total}
    flags = {n: {"by": [w for w, d in (("code", code), ("người chấm", judged)) if n in d],
                 "why": code.get(n) or judged[n]} for n in sorted({*code, *judged})}
    scores = dict({"nguon": round(1 - len(flags) / total, 3)}, **verdict["scores"])
    score = round(sum(WEIGHTS[k] * scores[k] for k in WEIGHTS), 3)
    return {"score": score, "scores": scores, "flags": flags, "issues": verdict["issues"],
            "passed": score >= THRESHOLD and not flags}


async def refine(ticket, items, ask=llm.ask, first=None):
    """Viết → chấm → sửa. Dừng khi đạt, khi điểm không tăng, khi gọi lỗi, hoặc hết MAX_ROUNDS. Trả bản đạt, không có thì bản điểm cao nhất.

    first: báo cáo có sẵn dùng làm bản đầu thay cho lần viết đầu tiên.
    """
    rounds, steps, best, stop, unscored = [], [], None, "het_vong", None
    with tempfile.TemporaryDirectory() as tmp:
        for n in range(1, MAX_ROUNDS + 1):
            if n == 1 and first:
                report = first
            else:
                issues = best and [f"Câu {k}: {f['why']}" for k, f in best["flags"].items()] + best["issues"]
                w = await aggregate.write(ticket, items, tmp, ask, best and best["report"], issues)
                steps.append(dict(w, step=f"write{n}"))
                if w["status"] != "ok":
                    stop = "loi_viet"
                    break
                report = w["data"]
            j = await judge(ticket, items, report, tmp, ask)
            steps.append(dict(j, step=f"judge{n}"))
            if j["status"] != "ok":
                stop, unscored = "loi_cham", report
                break
            this = dict({"round": n, "report": report}, **grade(report, items, j["data"]))
            rounds.append(this)
            if this["passed"]:  # xét trước điểm: bản sạch cờ thắng bản điểm cao hơn mà còn cờ
                best, stop = this, "dat"
                break
            if best and this["score"] <= best["score"]:
                stop = "khong_tang"
                break
            best = this
    if best:
        # Trả ra thì bỏ hẳn câu còn bị gắn cờ, kể cả khi chưa đạt.
        return {"status": "dat" if best["passed"] else "chua_dat", "stop": stop, "best_round": best["round"],
                "final": aggregate.strip(best["report"], best["flags"]), "rounds": rounds, "steps": steps}
    final = unscored and aggregate.strip(unscored, aggregate.check_sources(unscored, items))
    return {"status": "chua_cham" if final else "loi", "stop": stop, "best_round": None,
            "final": final, "rounds": rounds, "steps": steps}

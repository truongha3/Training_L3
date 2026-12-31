"""Hệ điều phối của O01, thêm retry cho tool, ngân sách chung và bước tạo ticket. Không sửa code O01."""
import sys
from pathlib import Path

O01 = Path(__file__).resolve().parent.parent / "O01"
sys.path.append(str(O01))
import llm  # noqa: E402
import orchestrator  # noqa: E402
import workers  # noqa: E402

import gateway  # noqa: E402
from budget import BudgetExhausted  # noqa: E402
from retry import ToolError, call_with_retry  # noqa: E402

MAX_REPROMPTS = 2  # output của model sai thì hỏi lại kèm đúng lỗi kiểm được
ESTIMATE = {"plan": 5_000, "worker": 25_000, "final": 12_000}  # token giữ chỗ, cao hơn số đo khi chạy thử một chút
ESTIMATE_USD = {"plan": 0.03, "worker": 0.06, "final": 0.06}  # USD giữ chỗ, theo số đo với sonnet; đổi model thì đo lại


def bad_quotes(cwd, data):
    return [f"quote không có trong {f['file']}: {f['quote'][:120]}" for f in data["findings"] if not workers.quote_ok(cwd, f)]


def best_of(done):
    """Chưa kịp tổng hợp thì lấy worker có kết luận và nhiều trích dẫn khớp nhất."""
    known = [w for w in done if w["cause"] != workers.UNKNOWN and w["quotes_ok"]]
    if not known:
        return workers.UNKNOWN, "chưa worker nào kết luận được"
    top = max(known, key=lambda w: w["quotes_ok"])
    return top["cause"], f"chỉ dựa vào worker {top['source']}, chưa tổng hợp"


async def triage(incident, url, budget, log, run_id, ask=llm.ask):
    done, problems, planned = [], [], []

    def spy(event, **kv):  # nhớ kế hoạch để biết nguồn nào chưa kịp xem khi hết ngân sách
        if event == "plan":
            planned.extend(t["source"] for t in kv["tasks"])
        log(event, **kv)

    async def fetch(source, cwd):
        name = f"read_{source}"
        try:
            got = await call_with_retry(lambda: gateway.send("GET", f"{url}/sources/{incident['id']}/{source}"),
                                        name, log, budget)
        except ToolError as e:
            problems.append(dict(e.as_result(), tool=name))
            raise
        for f in cwd.iterdir():  # O01 đã chép sẵn file; bỏ đi, chỉ dùng bản lấy qua tool
            f.unlink()
        for fname, text in got["files"].items():
            (cwd / Path(fname).name).write_text(text, encoding="utf-8")

    async def model(name, kind, prompt, system, schema, timeout, **kw):
        estimate, usd = ESTIMATE[kind], ESTIMATE_USD[kind]
        budget.reserve(estimate, name, usd)
        limit, r = min(timeout, budget.seconds_left()), None
        try:
            r = await ask(prompt, system, schema, timeout=limit, **kw)
        finally:
            known = r is not None and r["tokens_in"] is not None
            budget.settle(estimate, r["tokens_in"] + r["tokens_out"] if known else None,
                          usd, r["usd"] if r is not None else None)
        log("model_call", name=name, status=r["status"], error=r["error"], budget=budget.used())
        if r["status"] == "timeout" and limit < timeout:
            budget.stop(f"hết thời gian trong {name}")
        return r

    async def guarded(prompt, system, schema, cwd, tools="", timeout=60):
        """Thay cho llm.ask của O01. Lỗi mạng tới model do Claude Code tự retry, ở đây không retry chồng."""
        kw = {"system": system, "schema": schema, "cwd": cwd, "tools": tools, "timeout": timeout}
        if schema is not workers.SCHEMA:
            name = "plan" if schema is orchestrator.PLAN_SCHEMA else "final"
            return await model(name, name, prompt, **kw)
        source = cwd.name
        await fetch(source, cwd)
        r, asked = None, prompt
        for n in range(MAX_REPROMPTS + 1):
            try:
                new = await model(f"worker_{source}", "worker", asked, **kw)
            except BudgetExhausted:
                if r is None:
                    raise
                break  # đã có câu trả lời trước đó thì giữ, chỉ thôi hỏi lại
            if new["status"] != "ok":
                r = r or new
                break
            r, wrong = new, bad_quotes(cwd, new["data"])
            if not wrong:
                break
            log("model_output_error", name=f"worker_{source}", attempt=n + 1, errors=wrong,
                decision="hỏi lại kèm lỗi" if n < MAX_REPROMPTS else "giữ kết quả, trích dẫn sai bị đánh dấu")
            asked = f"{prompt}\n\nLần trả lời trước bị loại vì:\n- " + "\n- ".join(wrong) + "\nTrả lời lại, chép quote nguyên văn."
        if r["status"] == "ok":
            done.append({"source": source, "cause": r["data"]["cause"], "findings": r["data"]["findings"],
                         "quotes_ok": sum(workers.quote_ok(cwd, f) for f in r["data"]["findings"])})
        return r

    result, ticket = None, None
    try:
        result = await orchestrator.run(incident, spy, ask=guarded)
        if not budget.exhausted and result["status"] != "loi":
            failed = [s["source"] for s in result["steps"] if s["step"] == "worker" and s["status"] != "ok"]
            body = {"incident": incident["id"], "cause": result["cause"], "status": result["status"],
                    "needs_human": bool(failed) or result["status"] != "ket_luan", "sources_failed": failed}
            key = f"{run_id}:create_ticket"
            try:
                ticket = await call_with_retry(lambda: gateway.send("POST", f"{url}/tickets", body, key),
                                               "create_ticket", log, budget, side_effect=True, key=key)
            except ToolError as e:
                problems.append(dict(e.as_result(), tool="create_ticket", key=key))
    except BudgetExhausted:
        pass  # lý do nằm trong budget.exhausted

    if result and result["cause"] != workers.UNKNOWN:
        cause, basis = result["cause"], "bước tổng hợp"
    else:
        cause, basis = best_of(done) if budget.exhausted else (workers.UNKNOWN, "bước tổng hợp")
    out = {"run_id": run_id, "status": "budget_exhausted" if budget.exhausted else result["status"],
           "cause": cause, "basis": basis, "ticket": ticket,
           "needs_human": bool(budget.exhausted) or bool(problems) or result["status"] != "ket_luan",
           "problems": problems, "budget": {"limit": budget.limit, "used": budget.used(), "exhausted": budget.exhausted}}
    if budget.exhausted:
        out["partial"] = {"workers_done": done, "workers_missing": sorted(set(planned) - {w["source"] for w in done})}
    log("end", **{k: out[k] for k in ("status", "cause", "basis", "ticket", "needs_human")}, budget=out["budget"])
    return out

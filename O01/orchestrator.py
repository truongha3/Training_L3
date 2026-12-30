"""Bản B, orchestrator: lập kế hoạch → tối đa 3 worker song song → tổng hợp. Worker hỏng được ghi vào kết quả."""
import asyncio
import json
import tempfile

import llm
import workers

MAX_WORKERS = 3  # trần cứng cho mỗi sự cố, code cắt chứ không dựa vào prompt

PLAN_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["subtasks"],
    "properties": {"subtasks": {"type": "array", "minItems": 1, "items": {
        "type": "object", "additionalProperties": False, "required": ["source", "question"],
        "properties": {"source": {"type": "string", "enum": list(workers.SOURCES)}, "question": {"type": "string"}}}}}}
PLAN_SYSTEM = (
    "Bạn điều phối điều tra sự cố của hệ thống bán hàng Laptopshop. Chia thành các việc độc lập, mỗi việc giao cho một "
    f"worker chỉ xem được một nguồn. Tối đa {MAX_WORKERS} việc, xếp việc quan trọng trước, chỉ giao việc thật sự cần. "
    f"Worker không thấy nhau nên question phải tự đủ nghĩa.\nCác nguồn:\n{workers.SOURCE_LIST}")

FINAL_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["cause", "explanation", "used_workers"],
    "properties": {"cause": {"type": "string", "enum": list(workers.CAUSES)}, "explanation": {"type": "string"},
                   "used_workers": {"type": "array", "items": {"type": "string"}}}}
FINAL_SYSTEM = (
    "Bạn tổng hợp kết quả điều tra sự cố từ nhiều worker, mỗi worker chỉ xem một nguồn. Chỉ dùng điều có trong kết quả "
    "của worker. Phát hiện có quote_ok=false là trích dẫn không khớp file, không được dựa vào. Worker có status khác ok "
    "là không có dữ liệu, không được đoán thay. Ghép các nguồn để chọn một nguyên nhân gốc; các nguồn vẫn chưa đủ thì chọn "
    f"{workers.UNKNOWN}. explanation tối đa 3 câu, used_workers là mã các worker đã dùng.\n"
    f"Danh sách nguyên nhân:\n{workers.CATALOG}")


async def run(incident, log, ask=llm.ask, timeouts=None):
    """timeouts={"db": 1} dùng để ép một nguồn quá giờ khi thử lỗi."""
    timeouts = timeouts or {}
    with tempfile.TemporaryDirectory() as tmp:
        plan = await ask(f"Sự cố: {incident['ticket']}", PLAN_SYSTEM, PLAN_SCHEMA, cwd=tmp)
        steps = [dict(plan, step="plan")]
        wanted = plan["data"]["subtasks"] if plan["status"] == "ok" else []
        tasks, dropped = wanted[:MAX_WORKERS], wanted[MAX_WORKERS:]
        log("plan", status=plan["status"], error=plan["error"], tasks=tasks, dropped=dropped, max_workers=MAX_WORKERS)
        if not tasks:
            return {"cause": workers.UNKNOWN, "status": "loi", "steps": steps, "dropped": dropped}

        slots = asyncio.Semaphore(MAX_WORKERS)

        async def dispatch(n, task):
            wid, source = f"w{n}", task["source"]
            async with slots:
                log("worker_start", worker=wid, source=source, question=task["question"])
                try:
                    r = await workers.run(source, incident, task["question"], ask=ask,
                                          timeout=timeouts.get(source, workers.WORKER_TIMEOUT))
                except Exception as e:  # một worker hỏng không được làm sập các worker khác
                    r = {"status": "error", "error": repr(e), "data": None, "seconds": None, "calls": 1,
                         "tokens_in": None, "tokens_out": None, "usd": None}
                log("worker_end", worker=wid, source=source, **r)
                return dict(r, step="worker", worker=wid, source=source, question=task["question"])

        results = await asyncio.gather(*(dispatch(n, t) for n, t in enumerate(tasks, 1)))
        steps += results
        if all(r["status"] != "ok" for r in results):
            log("final", status="skipped", error="không worker nào có kết quả", data=None)
            return {"cause": workers.UNKNOWN, "status": "loi", "steps": steps, "dropped": dropped}

        brief = [{k: r[k] for k in ("worker", "source", "question", "status", "error", "data")} for r in results]
        final = await ask(f"Sự cố: {incident['ticket']}\n\nKết quả worker:\n{json.dumps(brief, ensure_ascii=False, indent=1)}",
                          FINAL_SYSTEM, FINAL_SCHEMA, cwd=tmp)
    log("final", status=final["status"], error=final["error"], data=final["data"])
    steps.append(dict(final, step="final"))
    if final["status"] != "ok":
        return {"cause": workers.UNKNOWN, "status": "loi", "steps": steps, "dropped": dropped}
    cause = final["data"]["cause"]
    return {"cause": cause, "status": "chuyen_nguoi" if cause == workers.UNKNOWN else "ket_luan",
            "steps": steps, "dropped": dropped}

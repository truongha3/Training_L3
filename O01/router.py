"""Bản A, routing: một lần gọi model chọn đúng một nguồn, một worker trả lời. unsure thì trả cho người."""
import tempfile

import llm
import workers

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["route", "reason"],
          "properties": {"route": {"type": "string", "enum": [*workers.SOURCES, "unsure"]}, "reason": {"type": "string"}}}
SYSTEM = ("Bạn phân loại sự cố của hệ thống bán hàng Laptopshop. Chọn đúng một nguồn có khả năng nhất chứa nguyên nhân. "
          f"Không đoán được thì chọn unsure.\nCác nguồn:\n{workers.SOURCE_LIST}")
QUESTION = "Tìm nguyên nhân gốc của sự cố."


async def run(incident, log, ask=llm.ask):
    with tempfile.TemporaryDirectory() as tmp:
        route = await ask(f"Sự cố: {incident['ticket']}", SYSTEM, SCHEMA, cwd=tmp)
    steps = [dict(route, step="route")]
    choice = route["data"]["route"] if route["status"] == "ok" else None
    log("route", status=route["status"], error=route["error"], data=route["data"])
    if choice is None:
        return {"cause": workers.UNKNOWN, "status": "loi", "steps": steps}
    if choice == "unsure":
        return {"cause": workers.UNKNOWN, "status": "chuyen_nguoi", "steps": steps}

    log("worker_start", worker="w1", source=choice, question=QUESTION)
    r = await workers.run(choice, incident, QUESTION, ask=ask)
    log("worker_end", worker="w1", source=choice, **r)
    steps.append(dict(r, step="worker", worker="w1", source=choice))
    if r["status"] != "ok":
        return {"cause": workers.UNKNOWN, "status": "loi", "steps": steps}
    cause = r["data"]["cause"]
    return {"cause": cause, "status": "chuyen_nguoi" if cause == workers.UNKNOWN else "ket_luan", "steps": steps}

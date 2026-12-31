"""Đối chứng: một agent tự đọc cả ba nguồn rồi kết luận. Cùng model, tool, dữ liệu và danh sách nguyên nhân với orchestrator."""
import shutil
import tempfile
from pathlib import Path

import llm
import workers

TIMEOUT = 180  # bằng tổng trần của orchestrator: 60 giây lập kế hoạch, 60 giây worker, 60 giây tổng hợp
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["cause", "findings", "explanation"],
    "properties": {"cause": workers.SCHEMA["properties"]["cause"], "findings": workers.SCHEMA["properties"]["findings"],
                   "explanation": {"type": "string"}}}
SYSTEM = (
    "Bạn điều tra sự cố của hệ thống bán hàng Laptopshop. Bằng chứng nằm trong ba thư mục con của thư mục hiện tại:\n"
    f"{workers.SOURCE_LIST}\nĐọc hết các file đó rồi trả lời.\n"
    "- findings: điều bạn thấy, kèm đường dẫn file và quote chép nguyên văn một dòng trong file.\n"
    f"- cause: ghép các nguồn để chọn một nguyên nhân gốc. Các nguồn vẫn chưa đủ thì chọn {workers.UNKNOWN}.\n"
    "- explanation: tối đa 3 câu.\n"
    f"Danh sách nguyên nhân:\n{workers.CATALOG}")


async def run(incident, log, ask=llm.ask):
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp).resolve() / "nguon"
        shutil.copytree(workers.DATA / "sources" / incident["id"], cwd)
        r = await ask(f"Sự cố: {incident['ticket']}", SYSTEM, SCHEMA, cwd=cwd, tools=workers.TOOLS, timeout=TIMEOUT)
        if r["status"] == "ok":
            for f in r["data"]["findings"]:
                f["quote_ok"] = any(workers.quote_ok(cwd / s, f) for s in workers.SOURCES)
    log("single", **r)
    steps = [dict(r, step="single")]
    if r["status"] != "ok":
        return {"cause": workers.UNKNOWN, "status": "loi", "steps": steps}
    cause = r["data"]["cause"]
    return {"cause": cause, "status": "chuyen_nguoi" if cause == workers.UNKNOWN else "ket_luan", "steps": steps}

"""Ba worker chỉ đọc: log, db, config. Mỗi worker chỉ thấy bản sao thư mục nguồn của mình."""
import json
import shutil
import tempfile
from pathlib import Path

import llm

DATA = Path(__file__).resolve().parent / "data"
CAUSES = json.loads((DATA / "causes.json").read_text(encoding="utf-8"))
UNKNOWN = "khong_du_bang_chung"
CATALOG = "\n".join(f"- {k}: {v}" for k, v in CAUSES.items())
SOURCES = {
    "log": "log ứng dụng của các service",
    "db": "ảnh chụp trạng thái database: phiên, lock, slow query, schema, replica, dữ liệu mẫu",
    "config": "file cấu hình đang chạy, lịch sử thay đổi cấu hình, thông tin tải",
}
SOURCE_LIST = "\n".join(f"- {k}: {v}" for k, v in SOURCES.items())
TOOLS = "Read,Grep,Glob"  # không có Agent nên worker không giao việc tiếp được, không có Bash/Edit/Write
WORKER_TIMEOUT = 60

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["cause", "findings", "missing"],
    "properties": {
        "cause": {"type": "string", "enum": list(CAUSES)},
        "findings": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["claim", "file", "quote"],
            "properties": {"claim": {"type": "string"}, "file": {"type": "string"}, "quote": {"type": "string"}}}},
        "missing": {"type": "string"}}}


def system_for(source):
    return (f"Bạn điều tra sự cố của hệ thống bán hàng Laptopshop. Bạn chỉ xem được một nguồn: {SOURCES[source]}. "
            "Các file nằm trong thư mục hiện tại. Đọc hết các file đó rồi trả lời.\n"
            "- findings: điều bạn thấy, kèm tên file và quote chép nguyên văn một dòng trong file.\n"
            f"- cause: chọn một mã trong danh sách. Nguồn của bạn chưa đủ để loại trừ khả năng khác thì chọn {UNKNOWN}.\n"
            "- missing: cần xem thêm gì ở nguồn khác, để trống nếu không cần.\n"
            f"Danh sách nguyên nhân:\n{CATALOG}")


def quote_ok(folder, finding):
    """Quote phải có thật trong file được dẫn (bỏ qua khác biệt khoảng trắng)."""
    f = (folder / Path(finding["file"]).name)
    squash = lambda s: " ".join(s.split())
    quote = squash(finding["quote"])
    return bool(quote) and f.is_file() and quote in squash(f.read_text(encoding="utf-8"))


async def run(source, incident, question, ask=llm.ask, timeout=WORKER_TIMEOUT):
    folder = DATA / "sources" / incident["id"] / source
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp).resolve() / source
        shutil.copytree(folder, cwd)
        r = await ask(f"Sự cố: {incident['ticket']}\n\nViệc của bạn: {question}", system_for(source), SCHEMA,
                      cwd=cwd, tools=TOOLS, timeout=timeout)
    if r["status"] == "ok":
        for f in r["data"]["findings"]:
            f["quote_ok"] = quote_ok(folder, f)
    return r

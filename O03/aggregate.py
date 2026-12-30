"""Bước tổng hợp: viết báo cáo từ output của worker, mỗi câu gắn mã nguồn. Code kiểm mã nguồn, không hỏi model."""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent / "O01"))
import llm  # noqa: E402
import workers  # noqa: E402

SECTIONS = {"su_viec": "Sự việc", "nguyen_nhan": "Nguyên nhân", "de_xuat": "Đề xuất"}
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["cause", "sentences"],
    "properties": {
        "cause": {"type": "string", "enum": list(workers.CAUSES)},
        "sentences": {"type": "array", "minItems": 1, "items": {
            "type": "object", "additionalProperties": False, "required": ["section", "text", "sources"],
            "properties": {"section": {"type": "string", "enum": list(SECTIONS)}, "text": {"type": "string"},
                           "sources": {"type": "array", "items": {"type": "string"}}}}}}}
SYSTEM = (
    "Bạn viết báo cáo sự cố cho người trực hệ thống Laptopshop, từ kết quả của các worker. Mỗi worker chỉ xem một nguồn.\n"
    "- Chỉ dùng ý có trong các phát hiện. Mỗi câu một ý, sources là mã của mọi phát hiện mà câu dựa vào, ví dụ log:1.\n"
    "- Không thêm số liệu, tên, thời điểm hay sự việc không có trong phát hiện. Worker không có dữ liệu thì không đoán thay.\n"
    "- Câu nguyen_nhan được ghép nhiều phát hiện, khi đó ghi đủ mã. Câu de_xuat phải dẫn phát hiện mà nó xử lý.\n"
    f"- Chưa đủ để kết luận thì cause là {workers.UNKNOWN}, và de_xuat nói cần lấy thêm gì.\n"
    "- text là câu văn thường, không chép mã nguồn vào text. Cả báo cáo tối đa 10 câu.\n"
    f"Danh sách nguyên nhân:\n{workers.CATALOG}")


def brief(results):
    """Output worker rút gọn và đánh mã. Trích dẫn không khớp file bị loại ở đây, bên viết không thấy."""
    out = []
    for r in results:
        item = {"worker": r["source"], "status": r["status"]}
        if r["status"] == "ok":
            d = r["data"]
            item["cause"] = d["cause"]
            item["findings"] = [{"id": f"{r['source']}:{n}", "claim": f["claim"], "file": f["file"], "quote": f["quote"]}
                                for n, f in enumerate(d["findings"], 1) if f["quote_ok"]]
            if d["missing"].strip():
                item["findings"].append({"id": f"{r['source']}:thieu", "claim": "Worker báo còn thiếu: " + d["missing"]})
        out.append(item)
    return out


def source_ids(items):
    return {f["id"] for w in items for f in w.get("findings", [])}


def as_text(items):
    return "Kết quả worker:\n" + json.dumps(items, ensure_ascii=False, indent=1)


def check_sources(report, items):
    """{số thứ tự câu: lý do} cho câu không có nguồn hoặc dẫn mã không tồn tại."""
    known, bad = source_ids(items), {}
    for n, s in enumerate(report["sentences"], 1):
        unknown = [i for i in s["sources"] if i not in known]
        if not s["sources"]:
            bad[n] = "không có nguồn"
        elif unknown:
            bad[n] = "nguồn không tồn tại: " + ", ".join(unknown)
    return bad


def strip(report, flags):
    """Bỏ câu bị gắn cờ. Không còn câu nguyên nhân nào thì cũng không giữ kết luận."""
    kept = [s for n, s in enumerate(report["sentences"], 1) if n not in flags]
    lost = flags and not any(s["section"] == "nguyen_nhan" for s in kept)
    return dict(report, sentences=kept, cause=workers.UNKNOWN if lost else report["cause"])


async def write(ticket, items, cwd, ask=llm.ask, previous=None, issues=None):
    prompt = f"Sự cố: {ticket}\n\n{as_text(items)}"
    if previous:
        prompt += (f"\n\nBản trước:\n{json.dumps(previous, ensure_ascii=False, indent=1)}\n\nGóp ý của người chấm:\n"
                   + "\n".join(f"- {i}" for i in issues)
                   + "\n\nViết lại cả báo cáo theo góp ý, giữ những câu đã đúng. Ý không có nguồn thì bỏ, không gắn đại một mã khác.")
    return await ask(prompt, SYSTEM, SCHEMA, cwd=cwd)

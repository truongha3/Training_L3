#!/usr/bin/env python3
"""Dựng RESULT.md từ logs/. Mã thoát 1 nếu có kịch bản dừng khác mong đợi."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
WANT = {"normal": ("completed", "xong việc, test xanh"), "turns": ("max_turns", "vòng lặp không dứt"),
        "tokens": ("token_budget", "chi phí vượt ngân sách"), "timeout": ("timeout", "treo, chạy quá lâu"),
        "repeat": ("repeated_call", "agent kẹt, gọi đi gọi lại một lệnh")}
rows, good = [], True
for name, (want, why) in WANT.items():
    ev = [json.loads(x) for x in (here / "logs" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]
    s, e = ev[0], ev[-1]
    ok = e["event"] == "end" and e["status"] == want
    good &= ok
    lim = s["limits"]
    rows.append(f"| {name} | {lim['max_turns']} / {lim['max_tokens']} / {lim['run_timeout']}s / {lim['max_repeat']} | {why} | `{e.get('status')}` | "
                f"{e.get('turns')} | {e.get('tokens')} | {e.get('secs')} | {'ĐẠT' if ok else 'HỎNG'} | "
                f"[log](logs/{name}.jsonl) |")
unit = (here / "logs/unit-test.txt").read_text(encoding="utf-8").strip().splitlines()
good &= unit[-1] == "OK"
(here / "RESULT.md").write_text("\n".join([
    "# A01 · Vòng lặp agent gỡ lỗi CI", "", "Sinh bằng `report.py` từ `logs/`. Model: " + s["model"] + ".", "",
    "## Năm kịch bản với model thật", "",
    "| Kịch bản | Giới hạn lượt / token / thời gian / gọi lặp | Chặn hoặc kiểm điều gì | Trạng thái dừng | Lượt | Token | Giây | Kết quả | Log |",
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |", *rows, "",
    "## Stop reason khó ép bằng model thật", "",
    "`test_agent.py` dùng model giả (câu trả lời viết sẵn) cho `max_tokens`, `refusal`, `pause_turn`, giá trị lạ, "
    "sai định dạng, báo xong sớm, tool lỗi lạ, cổng không chạy được test.", "", f"Kết quả: {unit[-3]} {unit[-1]}. Log: [unit-test.txt](logs/unit-test.txt).", ""]),
    encoding="utf-8")
print((here / "RESULT.md").read_text(encoding="utf-8"))
sys.exit(0 if good else 1)

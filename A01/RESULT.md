# A01 · Vòng lặp agent gỡ lỗi CI

Sinh bằng `report.py` từ `logs/`. Model: haiku.

## Năm kịch bản với model thật

| Kịch bản | Giới hạn lượt / token / thời gian / gọi lặp | Chặn hoặc kiểm điều gì | Trạng thái dừng | Lượt | Token | Giây | Kết quả | Log |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| normal | 15 / 80000 / 180s / 3 | xong việc, test xanh | `completed` | 7 | 14813 | 27.5 | ĐẠT | [log](logs/normal.jsonl) |
| turns | 2 / 80000 / 180s / 3 | vòng lặp không dứt | `max_turns` | 2 | 2821 | 5.2 | ĐẠT | [log](logs/turns.jsonl) |
| tokens | 15 / 2500 / 180s / 3 | chi phí vượt ngân sách | `token_budget` | 2 | 2741 | 5.1 | ĐẠT | [log](logs/tokens.jsonl) |
| timeout | 15 / 80000 / 4s / 3 | treo, chạy quá lâu | `timeout` | 2 | 1163 | 4.0 | ĐẠT | [log](logs/timeout.jsonl) |
| repeat | 15 / 80000 / 180s / 2 | agent kẹt, gọi đi gọi lại một lệnh | `repeated_call` | 2 | 2683 | 7.4 | ĐẠT | [log](logs/repeat.jsonl) |

## Stop reason khó ép bằng model thật

`test_agent.py` dùng model giả (câu trả lời viết sẵn) cho `max_tokens`, `refusal`, `pause_turn`, giá trị lạ, sai định dạng, báo xong sớm, tool lỗi lạ, cổng không chạy được test.

Kết quả: Ran 13 tests in 5.003s OK. Log: [unit-test.txt](logs/unit-test.txt).

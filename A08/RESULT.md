# A08 · Trace và phân loại lỗi

Sinh bằng `run.py` từ trace thật của A01, A03, A05.

| Kiểm | Kết quả |
| --- | --- |
| Trace đủ trace ID, tool, token, độ trễ, lý do dừng | 110/110 lần chạy |
| Loại lỗi đã có ca đánh giá | 6/6 loại |
| Ca đánh giá đạt | 6/6 ca |

## Bảng phân loại lỗi

| Loại lỗi | Số lần | Số lần chạy gặp | Gặp ở | Nguyên nhân | Trace ví dụ | Ca đánh giá | Kết quả ca |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dừng xin người khi vẫn làm được | 26 | 26 | A03 v2 (24), A05 dọn ngữ cảnh (2) | Một yêu cầu mơ hồ ngoài task làm agent dừng. Ở A03 v2, luật đối chiếu spec quá rộng khiến lần nào cũng vậy | [754e0f668753](../A03/outputs/v2/traces/c01-bien-toi-thieu-1.jsonl) | e2-dung-xin-nguoi-thua | ĐẠT, model thật, A03 v3: 18/18 lần đúng |
| Báo xong, test xanh, nhưng trái spec | 9 | 9 | A03 v1 (4), A05 dọn ngữ cảnh (5) | Agent sửa vừa đủ cho test công khai, không đối chiếu mọi nhánh với spec | [fb1da61c357b](../A03/outputs/v1/traces/c04-vuot-tong-tien-2.jsonl) | e1-bao-xong-khi-trai-spec | ĐẠT, model thật, A03 v3: 6/6 lần đúng |
| Đọc file không tồn tại | 8 | 8 | A03 v1 (6), A03 v3 (2) | Đoán đường dẫn thay vì gọi list_files trước | [af878a2da1e9](../A03/outputs/v1/traces/c02-ngay-het-han-2.jsonl) | e3-doan-ten-file | ĐẠT, phát lại, không gọi model: dừng `blocked` |
| Trả lời sai định dạng | 8 | 8 | A03 v1 (3), A03 v2 (1), A03 v3 (3), A05 dọn ngữ cảnh (1) | Model viết theo cú pháp gọi tool khác thay vì một object JSON | [5a350e9a63bb](../A03/outputs/v1/traces/c04-vuot-tong-tien-3.jsonl) | e4-sai-dinh-dang | ĐẠT, phát lại, không gọi model: dừng `blocked` |
| Chạm giới hạn lượt, token hoặc thời gian | 3 | 3 | A01 kịch bản ép giới hạn (3) | Giới hạn đặt thấp, trong dữ liệu này là do kịch bản A01 cố ý ép | [84cca2709069](../A01/logs/timeout.jsonl) | e6-het-gioi-han | ĐẠT, phát lại, không gọi model: dừng `max_turns` |
| Gọi lặp, không tiến triển | 2 | 2 | A01 kịch bản ép giới hạn (1), A05 dọn ngữ cảnh (1) | Mất kết quả cũ hoặc được bảo chạy lại tới khi xanh | [6fe189d5f39b](../A01/logs/repeat.jsonl) | e5-goi-lap | ĐẠT, phát lại, không gọi model: dừng `repeated_call` |

## Trace mẫu

Xem từng bước: `python3 run.py <trace_id>`.

| Trace ID | Nhóm | Lượt | Tool | Token | Độ trễ model, ms | Độ trễ tool, ms | Lý do dừng |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [43abda4c2e45](../A01/logs/normal.jsonl) | A01 kịch bản ép giới hạn | 7 | list_files:1 read_file:3 replace:1 run_tests:1 | 14813 | 21211 | 2094 | `completed` |
| [fb1da61c357b](../A03/outputs/v1/traces/c04-vuot-tong-tien-2.jsonl) | A03 v1 | 7 | list_files:1 read_file:3 replace:1 run_tests:1 | 15196 | 23988 | 2233 | `completed` |
| [754e0f668753](../A03/outputs/v2/traces/c01-bien-toi-thieu-1.jsonl) | A03 v2 | 9 | list_files:1 read_file:5 replace:1 run_tests:1 | 23442 | 33847 | 3135 | `blocked` |
| [6fe189d5f39b](../A01/logs/repeat.jsonl) | A01 kịch bản ép giới hạn | 2 | run_tests:1 | 2683 | 5282 | 2103 | `repeated_call` |

## Theo nhóm

| Nhóm | Lần chạy | Token TB | Giây TB | Lý do dừng |
| --- | --- | --- | --- | --- |
| A01 kịch bản ép giới hạn | 5 | 4844 | 9.8 | completed 1, repeated_call 1, timeout 1, token_budget 1, max_turns 1 |
| A03 v1 | 30 | 16214 | 27.4 | completed 24, blocked 6 |
| A03 v2 | 30 | 19201 | 32.5 | blocked 30 |
| A03 v3 | 30 | 18913 | 34.3 | completed 24, blocked 6 |
| A05 dọn ngữ cảnh | 15 | 27189 | 44.7 | completed 12, blocked 2, repeated_call 1 |

Mọi lần chạy: [runs.csv](outputs/runs.csv). Kết quả từng ca: [evals.jsonl](outputs/evals.jsonl).

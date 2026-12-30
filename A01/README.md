# A01

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**A01 Agent loop**

Vòng lặp quan sát, gọi tool, đánh giá và dừng. Bài mẫu: gỡ lỗi CI.

**Cần nộp:** Link code vòng lặp agent, kèm log một lần dừng đúng giới hạn.

**Tiêu chí:**
- Có giới hạn số lượt, token và thời gian
- Xử lý rõ từng stop reason, không lỗi âm thầm

## Bài làm

Agent gỡ lỗi CI cho module coupon của S06, đang đỏ vì một lỗi có thật: đơn bằng đúng mức tối thiểu bị từ chối.

| File | Nội dung |
| --- | --- |
| `agent.py` | Vòng lặp, 4 tool, giới hạn, ghi trace |
| `workspace.py` | Dựng module lỗi trong thư mục tạm, chạy `mvn test` |
| `test_agent.py` | Kiểm vòng lặp bằng model giả |
| `logs/`, `RESULT.md` | Kết quả chạy thật |

Log dừng đúng giới hạn: `logs/turns.jsonl`, `logs/tokens.jsonl`, `logs/timeout.jsonl`, `logs/repeat.jsonl`.

| Tình huống | Xử lý | Trạng thái |
| --- | --- | --- |
| `end_turn`, model xin gọi tool | Chạy tool, đưa kết quả vào hội thoại | chạy tiếp |
| `end_turn`, model báo xong | Harness tự chạy test, đỏ thì trả lại cho model | `completed` hoặc `gate_failed` |
| `end_turn`, model cần người quyết | Dừng, nêu câu hỏi | `blocked` |
| `max_tokens` | Dừng, không parse JSON dở | `truncated` |
| `pause_turn` | Gửi lại để chạy tiếp | chạy tiếp |
| `refusal` | Dừng, báo người | `refusal` |
| Giá trị lạ | Dừng, ghi giá trị đó | `unknown_stop` |
| Trả sai định dạng | Nhắc lại, tối đa 3 lần | `bad_output` |
| Gọi model lỗi | Dừng, tính là lỗi hạ tầng | `model_error` |
| Tool ném lỗi bất kỳ | Trả lỗi cho model đọc | chạy tiếp |
| Không chạy được test ở cổng, ví dụ thiếu `mvn` | Dừng, tính là lỗi hạ tầng | `gate_error` |
| Lỗi ngoài dự kiến trong vòng lặp | Dừng, vẫn ghi dòng `end` | `harness_error` |
| Chạm lượt, token, thời gian, gọi lặp | Dừng | `max_turns`, `token_budget`, `timeout`, `repeated_call` |

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập, `mvn`, Java 17, Python từ 3.9. Model mặc định haiku, đổi bằng `LAB_MODEL=sonnet`. `bash run.sh report` chỉ dựng lại `RESULT.md`.

## Giới hạn

- Model được gọi qua `claude -p` không kèm tool, vì máy chạy bài không có API key. Model trả JSON và vòng lặp tự đọc, nên `tool_use` ở đây là hành động trong JSON, không phải stop reason gốc của API. `end_turn` trong log là giá trị thật API trả về.
- `max_tokens`, `refusal`, `pause_turn` và giá trị lạ mới kiểm bằng model giả, chưa gặp với model thật.
- Ngân sách token kiểm trước mỗi lượt, nên có thể vượt tối đa bằng một lượt.
- Kịch bản `repeat` đặt ngưỡng gọi lặp là 2 thay vì 3, vì có lần model tự dừng trước lần thứ 3.
- `mvn test` chạy code trong thư mục tạm nhưng không có sandbox.

## Dùng lại cho project

`agent.py` là lõi cho `sdk-agent/`: đổi bộ tool và lệnh kiểm là dùng được cho việc khác. A03, A05, A08 đang dùng lại file này.

## Điều học được

- Tôi tưởng model quyết định khi nào dừng. Thực tế model chỉ đề xuất, harness mới quyết: 4 trong 5 log là do harness cắt.
- Nếu chỉ giữ hai giới hạn, tôi chọn số lượt và thời gian. Đổi lại, agent có thể gọi lặp một tool và tốn token cho tới khi hết lượt, nên vẫn cần chặn gọi lặp (`logs/repeat.jsonl`).
- Model báo xong khi việc có thể chưa xong, nên harness phải tự chạy test trước khi cho dừng.
- Test xanh chỉ chứng minh các ca đã viết đều qua. `logs/normal.jsonl` dừng ở `completed` dù yêu cầu "khách thân thiết được giảm thêm" trong spec chưa có trong code.

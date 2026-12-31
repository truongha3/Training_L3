# Chính sách retry và ngân sách

## Loại lỗi

| Loại | Ví dụ | Retry? | Tối đa | Ai sở hữu retry |
| --- | --- | --- | --- | --- |
| Tạm thời (`transient`) | 408, 429, 500, 502, 503, 504, 529, quá giờ, đứt kết nối | Có, chờ 0.5 → 1 → 2 giây có jitter, không sớm hơn `Retry-After` | 3 lần thử lại | `retry.py` |
| Tạm thời nhưng `Retry-After` quá 30 giây | 429 bắt chờ 120 giây | Không | 0 | `retry.py` |
| Nghiệp vụ (`tool_business`) | 404, 409, 422 | Không, trả `is_error` kèm lý do | 0 | Bên gọi tự đổi cách làm |
| Vĩnh viễn (`permanent`) | 400, 401, 403, các 4xx còn lại, lỗi lạ | Không, dừng nhánh đó và báo người | 0 | Người |
| Output model sai (`model_output`) | Trích dẫn không có trong file | Hỏi lại kèm đúng lỗi | 2 lần | `triage.py` |
| Lỗi mạng khi gọi model | 429, 529 từ API | Có | Theo Claude Code | Claude Code, code ở đây không retry chồng |

## Tác dụng phụ (tạo ticket)

- Luôn gửi idempotency key `run_id:step`. Các lần thử lại dùng cùng key nên server trả lại ticket cũ.
- Không có key: chỉ thử lại khi chắc chắn server chưa xử lý (429). Quá giờ hoặc 5xx thì dừng và báo "chưa rõ đã ghi hay chưa".

- Đã có một lần ghi chưa rõ kết quả thì lỗi sau đó hay hết ngân sách không che mất nó: `problems` giữ `unclear: true` kèm key để người kiểm tra trước khi tạo lại.
- Ticket ghi kèm `needs_human` và `sources_failed`.

## Ngân sách

Năm loại, dùng chung cho mọi worker của một lần chạy. Mức thường là `NORMAL` trong `inject.py`.

| Loại | Mức thường | Chạm trần thì | Ở đâu |
| --- | --- | --- | --- |
| Thời gian | 300 giây | Dừng, trả kết quả tốt nhất | `budget.py`: `need_seconds` |
| Số bước | 30, mỗi lần thử lại cũng là một bước | Như trên | `budget.py`: `step` |
| Token | 400000 | Như trên | `budget.py`: `reserve`, `settle` |
| Chi phí | 1 USD | Như trên | `budget.py`: `reserve`, `settle` |
| Song song | 3 worker mỗi sự cố | Bỏ việc vượt trần, ghi vào `dropped` | `../O01/orchestrator.py`: `MAX_WORKERS` |

- Gọi model phải giữ chỗ token và tiền trước. Không giữ chỗ thì các worker song song cùng thấy "còn tiền" và cùng vượt trần.
- Model quá giờ thì không biết đã tiêu bao nhiêu, tính đủ phần đã giữ, cả token lẫn tiền.
- Chờ backoff mà quá thời gian còn lại thì dừng luôn, không ngủ.
- Hết ngân sách: trả `status: budget_exhausted`, nguyên nhân tốt nhất đang có, dựa vào đâu, nguồn nào chưa xem. Không tạo ticket nữa.

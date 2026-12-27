# Bảng quyền của skill clean-test-data

Skill dọn đơn test cũ trong database staging. Xoá không hoàn tác được, nên mức tự do là **thấp**: chỉ chạy hai script cố định.

| Quyền | Chọn | Vì sao | Đặt ở đâu |
| --- | --- | --- | --- |
| Đọc file trong thư mục skill | Cho | Chỉ đọc, không ảnh hưởng dữ liệu | Mặc định của Claude Code |
| Chạy `preview.sh` | Cho | Mở database ở chế độ chỉ đọc, người dùng cần thông tin này để quyết định | `allow` |
| Chạy `delete.sh` | Hỏi | Skill cần quyền này để làm việc, nhưng xoá không lấy lại được nên người dùng phải duyệt | `ask` |
| Chạy `sqlite3` tuỳ ý | Chặn | Bỏ qua mọi bước kiểm trong script, có thể xoá cả đơn khách thật | `deny` |
| Sửa file trong dự án | Chặn | Skill không cần. Nếu sửa được `delete.sh` thì các bước kiểm mất tác dụng | `deny` |
| Truy cập mạng | Chặn | Skill không cần. Chặn để dữ liệu đơn hàng không bị gửi ra ngoài | `deny` |

## Các lớp chặn xoá nhầm

1. `is_test = 1` và tên database viết cứng trong script, không nhận từ tham số.
2. `delete.sh` cần số đơn đã xem trước. Số đơn thay đổi thì không xoá.
3. Người dùng duyệt hai lần: trả lời sau khi xem trước, và bấm đồng ý khi Claude Code hỏi quyền.

## Rủi ro còn lại

- `deny` so theo câu lệnh, nên không chặn được mọi cách lách, ví dụ gọi SQLite qua Python hoặc `bash -c`. Lệnh như vậy không có trong `allow` nên Claude Code vẫn hỏi ở chế độ quyền mặc định.
- Đơn khách thật bị gắn nhầm `is_test = 1` vẫn có thể bị xoá.
- Khi dùng database thật, cần tài khoản chỉ có quyền trên staging và có backup.

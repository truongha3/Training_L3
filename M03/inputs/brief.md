# Brief: đề xuất API mã giảm giá và hủy đơn

**Mục tiêu:** đề xuất một HTTP API JSON cho phần mã giảm giá khi thanh toán và khách tự hủy đơn của Laptopshop, kèm bản chạy thử được.

**Input (chỉ đọc, ở thư mục hiện tại):** `req-1-order-detail-cancel.md`, `req-5-coupon.md`, `coupon.md` (spec tính tiền giảm), `seed.json` (dữ liệu giả lập).

**Phạm vi:** bốn thao tác: khách kiểm tra mã trước khi đặt; đặt hàng, có hoặc không có mã; xem một đơn của mình; hủy một đơn của mình.
**Ngoài phạm vi:** admin quản lý mã, thanh toán, đăng nhập, giao diện, "khách thân thiết".

**Đã chốt, không đổi:**
- Chạy bằng `python3 server.py --port <cổng> --seed <seed.json> --today <YYYY-MM-DD>`, nghe ở 127.0.0.1, dữ liệu giữ trong bộ nhớ, phục vụ được nhiều request cùng lúc.
- Python 3.9, chỉ dùng thư viện chuẩn.
- Người dùng nhận biết qua header `X-User`. Tiền là số nguyên, đơn vị đồng.

**Bạn tự thiết kế:** đường dẫn, method, tên trường, mã HTTP, hình dạng lỗi, và cách xử lý những chỗ đề không nói rõ.

**Tool được dùng:** Read, Write, Edit trong thư mục hiện tại. Không có Bash; harness sẽ chạy server và gửi lại lỗi nếu không chạy được.

**Output, đúng ba file ở thư mục hiện tại:**
1. `API.md`, tối đa 150 dòng: từng endpoint với request, response, lỗi. Cuối file có mục `## Điểm tự quyết`: bảng `| Điểm | Chọn | Vì sao |` cho mọi chỗ đề không nói rõ.
2. `server.py`: bản chạy thử đúng theo `API.md`.
3. `client.py`: lớp chuyển để so được với API khác. Nó chỉ gọi HTTP và đổi tên trường, không tự tính hay sửa kết quả của server. Gồm:
   - `ROUTES`: dict với đúng 4 khóa `check`, `place`, `get`, `cancel`, giá trị dạng `"POST /duong/dan/{id}"`.
   - `check(base, user, code, items)`, `place(base, user, items, code=None)`, `get(base, user, order_id)`, `cancel(base, user, order_id)`. `base` dạng `http://127.0.0.1:8000`, `items` là list `{"product_id": int, "quantity": int}`.
   - Mỗi hàm trả về dict: `http` (mã HTTP), `ok` (bool, thao tác có được chấp nhận không), `reason`, `body` (JSON gốc của server). Lỗi 4xx cũng trả dict này, không ném exception.
   - `reason` là `None` khi `ok`, còn lại là một trong `CODE_NOT_FOUND`, `EXPIRED`, `EXHAUSTED`, `MIN_ORDER`, `OUT_OF_STOCK`, `NOT_PENDING`, `ORDER_NOT_FOUND`, `FORBIDDEN`, `OTHER`.
   - `check` khi `ok` có thêm `discount`. `place` khi `ok` có thêm `order_id`, `discount`, `total`. `get` khi `ok` có thêm `status`, `coupon_code`, `discount`, `total`.

**Bằng chứng bắt buộc:** câu trả lời cuối, tối đa 15 dòng: mỗi dòng của REQ-1, REQ-5 và spec được xử lý ở hàm nào trong `server.py`, chỗ nào chưa chắc. Không nói đã chạy thử.

**Dừng khi:** đủ ba file. Thiếu thông tin thì tự quyết và ghi vào `## Điểm tự quyết`, không hỏi lại.

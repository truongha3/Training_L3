# API mã giảm giá và hủy đơn: Laptopshop

Chạy: `python3 server.py --port 8000 --seed seed.json --today 2026-12-30`

## Quy ước chung

- JSON UTF-8. Tiền là số nguyên, đơn vị đồng. Ngày dạng `YYYY-MM-DD`.
- Mọi endpoint cần header `X-User`.
- `items`: mảng không rỗng gồm `{"product_id": int, "quantity": int ≥ 1}`.
- Lỗi: `{"error": {"code": "...", "message": "...", ...trường thêm}}`. Chương trình dựa vào `code`; `message` để hiển thị.

Lỗi chung cho mọi endpoint:

| HTTP | code | Khi nào |
|---|---|---|
| 400 | `INVALID_REQUEST` | Body không phải JSON object, thiếu hoặc sai kiểu trường |
| 401 | `UNAUTHENTICATED` | Thiếu hoặc rỗng `X-User` |
| 404 | `NOT_FOUND` | Đường dẫn không tồn tại |
| 405 | `METHOD_NOT_ALLOWED` | Sai method |
| 413 | `PAYLOAD_TOO_LARGE` | Body trên 64 KiB |
| 500 | `INTERNAL` | Lỗi ngoài dự kiến |

## 1. Kiểm tra mã: `POST /coupons/check`

Chỉ tính thử: không giữ lượt, không giữ hàng.

```json
{"coupon_code": "SALE10", "items": [{"product_id": 2, "quantity": 1}]}
```

`200`:

```json
{"coupon_code": "SALE10", "subtotal": 199999, "discount": 19999, "total": 180000}
```

Lỗi: xét theo thứ tự từ trên xuống, trả lỗi đầu tiên.

| HTTP | code | Khi nào | Trường thêm |
|---|---|---|---|
| 422 | `PRODUCT_NOT_FOUND` | Sản phẩm không tồn tại | `product_id` |
| 422 | `CODE_NOT_FOUND` | Mã không tồn tại hoặc đã tắt | |
| 422 | `EXPIRED` | Hôm nay sau `expires_on` | |
| 409 | `EXHAUSTED` | Đã dùng đủ số lượt | |
| 422 | `MIN_ORDER` | `subtotal` nhỏ hơn mức tối thiểu | `min_order`, `subtotal` |

## 2. Đặt hàng: `POST /orders`

```json
{
  "items": [{"product_id": 1, "quantity": 1}],
  "coupon_code": "BIG500K",
  "recipient": {"name": "An", "phone": "0900000000", "address": "1 Lê Lợi"},
  "payment_method": "COD"
}
```

- Chỉ `items` là bắt buộc. `coupon_code` vắng hoặc `null` là không dùng mã.
- `recipient` vắng hoặc `null` được chấp nhận; nếu gửi thì đủ cả ba trường, chuỗi không rỗng.
- `payment_method`: `COD` (mặc định) hoặc `BANK_TRANSFER`. Chỉ ghi nhận, không thu tiền.
- Giá và mức giảm do server tính; số tiền client gửi lên bị bỏ qua.

`201` trả về **đối tượng đơn**:

```json
{
  "id": 901,
  "user": "an",
  "status": "PENDING",
  "items": [{"product_id": 1, "name": "Laptop A", "unit_price": 15000000, "quantity": 1, "line_total": 15000000}],
  "subtotal": 15000000,
  "discount": 500000,
  "total": 14500000,
  "coupon_code": "BIG500K",
  "recipient": {"name": "An", "phone": "0900000000", "address": "1 Lê Lợi"},
  "payment_method": "COD",
  "created_on": "2026-12-30"
}
```

Lỗi: `PRODUCT_NOT_FOUND`, rồi `409 OUT_OF_STOCK` (kèm `product_id`, `available`), rồi các lỗi mã như mục 1.
Có lỗi thì không tạo đơn, không trừ kho, không tốn lượt. Mã hỏng thì **không** tự đặt đơn giá đầy đủ.

## 3. Xem đơn: `GET /orders/{id}`

`200` trả về đối tượng đơn như mục 2. `status` có thể là `PENDING`, `CANCELLED`, hoặc trạng thái khác có sẵn trong dữ liệu (ví dụ `SHIPPING`).
Đơn có sẵn trong seed có `recipient`, `payment_method`, `created_on` là `null`.

| HTTP | code | Khi nào |
|---|---|---|
| 404 | `ORDER_NOT_FOUND` | Không có đơn, id không phải số, hoặc đơn của người khác |

## 4. Hủy đơn: `POST /orders/{id}/cancel`

Không cần body. `200` trả về đối tượng đơn với `status: "CANCELLED"`.
Cùng lúc đó: hoàn tồn kho, trừ số đã bán, trả một lượt mã (nếu đơn có mã). `discount`, `total`, `coupon_code` trên đơn giữ nguyên.

| HTTP | code | Khi nào | Trường thêm |
|---|---|---|---|
| 404 | `ORDER_NOT_FOUND` | Không có đơn, id không phải số, hoặc đơn của người khác | |
| 409 | `NOT_PENDING` | Đơn không ở `PENDING`, kể cả đã hủy | `status` |

## Điểm tự quyết

Bản gộp từ hai đề xuất. Các điểm hai bên khác nhau và lý do chọn: [DECISION.md](../DECISION.md).

| Điểm | Chọn | Vì sao |
|---|---|---|
| Đơn của người khác | 404 `ORDER_NOT_FOUND`, không dùng 403 | Id tăng dần; 403 sẽ cho biết đơn nào tồn tại |
| Hủy lần thứ hai | 409 `NOT_PENDING` | Báo đúng trạng thái; kho và lượt chỉ hoàn một lần |
| Lỗi mã: 422 hay 409 | Hết lượt, hết kho, sai trạng thái là 409; còn lại 422 | 409 cho xung đột với trạng thái hiện tại |
| Nhiều lỗi mã cùng lúc | Không tồn tại, hết hạn, hết lượt, chưa đủ tối thiểu | Lỗi khách không sửa được thì báo trước |
| Mã đã tắt (`active: false`) | `CODE_NOT_FOUND` | Không lộ mã đã tắt; seed không có trường này thì coi là đang bật |
| Chữ hoa, khoảng trắng trong mã | Bỏ khoảng trắng hai đầu, không phân biệt hoa thường | Khách gõ tay |
| Chuỗi mã rỗng | `CODE_NOT_FOUND` | Chỉ vắng hoặc `null` mới là không dùng mã |
| "Tổng tiền" để tính giảm và so mức tối thiểu | Tiền hàng (`subtotal`) trước giảm | Đề không có phí ship hay thuế |
| Giới hạn mỗi khách | Không có | Đề chỉ nói tổng số lượt |
| Lúc nào tính một lượt | Khi đặt đơn thành công; kiểm tra mã không tính | Không để việc xem thử chiếm lượt |
| Hủy đơn dùng mã đã hết hạn hoặc đã tắt | Vẫn trả lượt | REQ-5: hủy đơn thì trả lại lượt |
| Kiểm tra mã khi hết kho | Không xét tồn kho | Thao tác này chỉ kiểm tra mã; kho xét lúc đặt |
| Đơn vừa thiếu kho vừa lỗi mã | Báo `OUT_OF_STOCK` | Phải sửa giỏ trước, mức giảm phụ thuộc giỏ |
| Số dòng trong giỏ | Không giới hạn riêng | Đề không nói; body đã bị chặn ở 64 KiB |
| Id đơn không phải số | 404 `ORDER_NOT_FOUND` | Client chỉ xử lý một mã cho "không thấy đơn" |
| Một sản phẩm ở nhiều dòng | Cộng dồn thành một dòng | Kiểm kho đúng trên tổng số lượng |
| Người nhận, cách thanh toán | Không bắt buộc; mặc định `COD` | REQ-1 cần hiển thị, nhưng khung `place` chỉ gửi hàng và mã |
| Số đã bán | Tăng khi đặt, giảm khi hủy; khởi tạo từ đơn chưa hủy trong seed; không trả qua API | Seed không có trường này; ngoài bốn thao tác |
| Giá của đơn có sẵn trong seed | Dòng hàng lấy giá hiện tại; tổng tiền giữ theo seed | Seed không lưu đơn giá |
| Gửi đặt hàng hai lần | Tạo hai đơn | Đề không yêu cầu; bản thật nên có khóa chống trùng |
| Nhiều request cùng lúc | Một khóa chung cho mọi đọc, ghi | Đơn giản, đủ cho một tiến trình giữ dữ liệu trong bộ nhớ |
| "Khách thân thiết được giảm thêm" | Chưa làm | Ngoài phạm vi |

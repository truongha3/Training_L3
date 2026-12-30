# API mã giảm giá và hủy đơn (Laptopshop)

Chạy: `python3 server.py --port 8000 --seed seed.json --today 2026-12-30`

## Quy ước chung
- Body và response là JSON UTF-8. Body tối đa 64 KB.
- Bắt buộc header `X-User`. Tiền là số nguyên, đơn vị đồng.
- Lỗi luôn có dạng `{"error": {"code": "EXPIRED", "message": "Mã đã hết hạn ngày 2026-01-31."}}`. Client dựa vào `code`; `message` để hiển thị.
- `items`: 1 đến 100 dòng `{"product_id": int, "quantity": int >= 1}`.

Lỗi chung cho mọi endpoint:

| HTTP | code | Khi nào |
|---|---|---|
| 400 | `INVALID_REQUEST` | Body không phải JSON object, hoặc trường sai kiểu, thiếu |
| 401 | `UNAUTHENTICATED` | Thiếu hoặc rỗng `X-User` |
| 404 | `NOT_FOUND` | Sai đường dẫn |
| 405 | `METHOD_NOT_ALLOWED` | Sai method |
| 413 | `BODY_TOO_LARGE` | Body quá 64 KB |
| 500 | `INTERNAL` | Lỗi ngoài dự kiến |

## 1. Kiểm tra mã: `POST /coupons/check`
Chỉ xem trước: không giữ lượt, không giữ hàng.

```json
{"coupon_code": "SALE10", "items": [{"product_id": 2, "quantity": 1}]}
```
`200`:
```json
{"coupon_code": "SALE10", "subtotal": 199999, "discount": 19999, "total": 180000}
```
Lỗi, xét theo thứ tự trong bảng:

| HTTP | code | Khi nào |
|---|---|---|
| 422 | `PRODUCT_NOT_FOUND` | Có sản phẩm không tồn tại |
| 422 | `CODE_NOT_FOUND` | Mã không tồn tại hoặc đã tắt |
| 422 | `EXPIRED` | `today` sau `expires_on` |
| 422 | `MIN_ORDER` | Tổng tiền hàng nhỏ hơn mức tối thiểu |
| 422 | `EXHAUSTED` | Đã dùng hết lượt |

## 2. Đặt hàng: `POST /orders`
`coupon_code`, `recipient`, `payment_method` đều không bắt buộc.

```json
{
  "items": [{"product_id": 2, "quantity": 1}],
  "coupon_code": "SALE10",
  "recipient": {"name": "An", "phone": "0900000000", "address": "Hà Nội"},
  "payment_method": "COD"
}
```
- `coupon_code` vắng hoặc `null`: đặt không dùng mã.
- `recipient`: vắng hoặc `null` thì lưu `null`; nếu gửi thì cần đủ ba chuỗi khác rỗng.
- `payment_method`: `COD` (mặc định) hoặc `BANK_TRANSFER`.

`201`, trả về đơn (dùng chung cho cả ba endpoint đơn hàng):
```json
{
  "id": 901,
  "status": "PENDING",
  "items": [{"product_id": 2, "name": "Chuột B", "unit_price": 199999, "quantity": 1, "line_total": 199999}],
  "recipient": {"name": "An", "phone": "0900000000", "address": "Hà Nội"},
  "payment": {"method": "COD"},
  "subtotal": 199999,
  "coupon_code": "SALE10",
  "discount": 19999,
  "total": 180000
}
```
Khi có lỗi, không tạo đơn, không trừ kho, không trừ lượt.

| HTTP | code | Khi nào |
|---|---|---|
| 422 | `PRODUCT_NOT_FOUND` | Có sản phẩm không tồn tại |
| 409 | `OUT_OF_STOCK` | Số lượng vượt tồn kho (xét trước mã) |
| 422 | `CODE_NOT_FOUND`, `EXPIRED`, `MIN_ORDER`, `EXHAUSTED` | Như mục 1 |

## 3. Xem đơn: `GET /orders/{id}`
`200`: đơn như mục 2.

| HTTP | code | Khi nào |
|---|---|---|
| 404 | `ORDER_NOT_FOUND` | Đơn không tồn tại **hoặc là của người khác** |

## 4. Hủy đơn: `POST /orders/{id}/cancel`
Không cần body. `200`: đơn với `"status": "CANCELLED"`. Cùng lúc đó hoàn tồn kho, giảm số đã bán, trả một lượt mã.

| HTTP | code | Khi nào |
|---|---|---|
| 404 | `ORDER_NOT_FOUND` | Đơn không tồn tại hoặc là của người khác |
| 409 | `NOT_PENDING` | Đơn không còn `PENDING`, kể cả đã hủy |

## Điểm tự quyết

| Điểm | Chọn | Vì sao |
|---|---|---|
| Đơn của người khác | 404 `ORDER_NOT_FOUND`, không dùng `FORBIDDEN` | Id tăng dần, trả 403 sẽ lộ đơn nào tồn tại |
| Hủy lần hai | 409 `NOT_PENDING` | Đúng luật "chỉ hủy PENDING"; không hoàn kho lần nữa |
| Mã lỗi khi đặt hàng | Từ chối cả đơn, không âm thầm bỏ mã | Khách không bị tính giá cao hơn giá đã thấy |
| Mã vi phạm nhiều điều kiện | Báo một lỗi: không tồn tại, hết hạn, chưa đủ mức, hết lượt | Cần một thứ tự cố định |
| Mã đã tắt | `CODE_NOT_FOUND` | Không tiết lộ mã nội bộ; danh sách lý do không có "đã tắt" |
| Chữ hoa, khoảng trắng trong mã | Bỏ khoảng trắng đầu cuối, không phân biệt hoa thường | Khách gõ tay |
| Mã là chuỗi rỗng | `CODE_NOT_FOUND`; chỉ vắng hoặc `null` là không dùng mã | Không đoán ý client |
| Nền tính giảm và mức tối thiểu | Tổng tiền hàng trước giảm | Spec nói "tổng tiền"; chưa có phí ship |
| `check` và tồn kho | `check` không xét tồn kho | Thao tác này chỉ kiểm tra mã; kho được xét khi đặt |
| Giá ở `check` và lúc đặt | Server luôn tự tính từ giá hiện tại, bỏ qua số tiền client gửi | REQ-5: server tính lại |
| Sản phẩm lặp trong `items` | Gộp số lượng | Tránh lách kiểm tra tồn kho |
| Số lượt mỗi khách | Không giới hạn riêng | Đề chỉ nêu tổng số lượt |
| Trả lượt khi hủy mã đã hết hạn | Vẫn trả | Số lượt phản ánh đơn còn hiệu lực; hạn được xét riêng |
| Người nhận, thanh toán | Trường tùy chọn; mặc định `null` và `COD` | REQ-1 cần hiển thị, nhưng thao tác đặt tối thiểu chỉ có sản phẩm và mã |
| "Số đã bán" | Trường `sold` trong bộ nhớ, không trả qua API; nếu seed không có thì tính từ đơn chưa hủy | Seed không có trường này |
| `used` trong seed | Coi là đã gồm các đơn có sẵn | Tránh đếm hai lần |
| Gửi đặt hàng hai lần | Tạo hai đơn, không có idempotency key | Đề không yêu cầu; cần thêm trước khi dùng thật |
| Mã HTTP cho lỗi nghiệp vụ | 422 cho mã và sản phẩm; 409 cho kho và trạng thái đơn | 409 là xung đột với trạng thái hiện tại |
| Ai được coi là người dùng | Tin `X-User`, không đối chiếu danh sách | Đăng nhập ngoài phạm vi; không an toàn để chạy thật |
| "Khách thân thiết được giảm thêm" | Không làm | Ngoài phạm vi |

# M03 · Đối chiếu hai đề xuất API

Sinh bằng `run.py report` từ `outputs/`. Dữ liệu trong `inputs/seed.json` là giả lập.

## Hai phiên đề xuất

Cùng brief, khác thư mục, chạy cùng lúc, không thấy nhau.

| Phiên | Model | Số vòng | Lượt | USD | File gọi tới ngoài thư mục riêng | File |
| --- | --- | --- | --- | --- | --- | --- |
| A | claude-sonnet-5-6 | 1 | 8 | 0.2276 | 0 | [API.md](outputs/a/API.md), [server.py](outputs/a/server.py), [session.jsonl](outputs/a/session.jsonl) |
| B | claude-sonnet-5-6 | 1 | 8 | 0.2196 | 0 | [API.md](outputs/b/API.md), [server.py](outputs/b/server.py), [session.jsonl](outputs/b/session.jsonl) |

## Điểm có nguồn trong đề hoặc spec

| Điểm | Nguồn | Phải có | A | B | Bản gộp |
| --- | --- | --- | --- | --- | --- |
| Giảm 10% của 599.997 làm tròn xuống | spec S06 | `59999` | ĐẠT | ĐẠT | ĐẠT |
| Đơn bằng đúng mức tối thiểu vẫn được giảm | spec S06 | `nhận` | ĐẠT | ĐẠT | ĐẠT |
| Mã 500.000 trên đơn 199.999: [giảm, tổng] | spec S06, REQ-5 | `[199999, 0]` | ĐẠT | ĐẠT | ĐẠT |
| Mã còn dùng được trong ngày hết hạn | spec S06 | `nhận` | ĐẠT | ĐẠT | ĐẠT |
| Qua ngày hết hạn một ngày thì từ chối | spec S06 | `EXPIRED` | ĐẠT | ĐẠT | ĐẠT |
| Lý do khi mã [sai, hết hạn, hết lượt, chưa đủ đơn] | REQ-5 | `["CODE_NOT_FOUND", "EXPIRED", "EXHAUSTED", "MIN_ORDER"]` | ĐẠT | ĐẠT | ĐẠT |
| Đơn lưu [mã, tiền giảm, tổng] | REQ-5 | `["SALE10", 1500000, 13500000]` | ĐẠT | ĐẠT | ĐẠT |
| 20 người đặt cùng lúc với mã còn 1 lượt: số đơn được nhận | REQ-5 | `1` | ĐẠT | ĐẠT | ĐẠT |
| Hủy đơn thì mã dùng lại được | REQ-5 | `true` | ĐẠT | ĐẠT | ĐẠT |
| Hủy hai lần chỉ trả một lượt: [đặt lại, đặt thêm] | REQ-5 | `[true, false]` | ĐẠT | ĐẠT | ĐẠT |
| Hủy hai lần chỉ hoàn kho một lần: [đặt lại 5, đặt thêm 1] | REQ-1 | `[true, false]` | ĐẠT | ĐẠT | ĐẠT |
| Hủy đơn PENDING: [được, trạng thái] | REQ-1 | `[true, "CANCELLED"]` | ĐẠT | ĐẠT | ĐẠT |
| Không hủy được đơn SHIPPING | REQ-1 | `NOT_PENDING` | ĐẠT | ĐẠT | ĐẠT |
| Người khác [xem, hủy] đơn, trạng thái sau đó | REQ-1 | `[false, false, "PENDING"]` | ĐẠT | ĐẠT | ĐẠT |
| **Tổng đạt** | | | 14/14 | 14/14 | 14/14 |

## Điểm đề không nói rõ

Chỉ ghi lại hành vi, không có đúng sai.

| Điểm | A | B | Bản gộp | A và B |
| --- | --- | --- | --- | --- |
| Đường dẫn bốn thao tác | `["POST /coupons/check", "POST /orders", "GET /orders/{id}", "POST /orders/{id}/cancel"]` | `["POST /coupons/check", "POST /orders", "GET /orders/{id}", "POST /orders/{id}/cancel"]` | `["POST /coupons/check", "POST /orders", "GET /orders/{id}", "POST /orders/{id}/cancel"]` | giống |
| Mã HTTP khi kiểm tra mã [sai, hết hạn, hết lượt, chưa đủ đơn] | `[422, 422, 409, 422]` | `[422, 422, 422, 422]` | `[422, 422, 409, 422]` | VÊNH |
| Hình dạng JSON khi mã sai | `{"error": {"code": "str", "message": "str"}}` | `{"error": {"code": "str", "message": "str"}}` | `{"error": {"code": "str", "message": "str"}}` | giống |
| Đặt hàng kèm mã hết hạn: [kết quả, HTTP] | `["EXPIRED", 422]` | `["EXPIRED", 422]` | `["EXPIRED", 422]` | giống |
| Mã HTTP khi đặt hàng thành công | `201` | `201` | `201` | giống |
| Mã HTTP khi [xem, hủy] đơn người khác | `[404, 404]` | `[404, 404]` | `[404, 404]` | giống |
| Hủy lần thứ hai: [kết quả, HTTP] | `["NOT_PENDING", 409]` | `["NOT_PENDING", 409]` | `["NOT_PENDING", 409]` | giống |
| Đặt với mã còn 1 lượt sau khi đã có hai lần kiểm tra | `nhận` | `nhận` | `nhận` | giống |
| Nhập mã bằng chữ thường | `nhận` | `nhận` | `nhận` | giống |
| Nhập mã có khoảng trắng hai đầu | `nhận` | `nhận` | `nhận` | giống |
| Một người dùng cùng mã hai lần | `nhận` | `nhận` | `nhận` | giống |
| Đặt hàng với số lượng 0: [được nhận, HTTP] | `[false, 400]` | `[false, 400]` | `[false, 400]` | giống |
| Mã vừa hết lượt vừa chưa đủ mức tối thiểu: báo lỗi nào | `EXHAUSTED` | `MIN_ORDER` | `EXHAUSTED` | VÊNH |
| Tên trường mã khi kiểm tra: [gửi lên, trả về] | `[["code"], ["code"]]` | `[["coupon_code"], ["coupon_code"]]` | `[["coupon_code"], ["coupon_code"]]` | VÊNH |
| Sản phẩm không tồn tại: [mã lỗi, HTTP] | `["UNKNOWN_PRODUCT", 422]` | `["PRODUCT_NOT_FOUND", 422]` | `["PRODUCT_NOT_FOUND", 422]` | VÊNH |
| Trường thêm trong lỗi [sản phẩm lạ, hết kho, chưa đủ đơn, không PENDING] | `[["product_id"], ["available", "product_id"], ["min_order", "subtotal"], ["status"]]` | `[[], [], [], []]` | `[["product_id"], ["available", "product_id"], ["min_order", "subtotal"], ["status"]]` | VÊNH |
| Tên trường cách thanh toán trong đơn | `payment_method` | `payment.method` | `payment_method` | VÊNH |
| Cách thanh toán của đơn cũ không có dữ liệu này | `null` | `COD` | `null` | VÊNH |
| Các trường khác trong đơn | `["coupon_code", "created_on", "discount", "id", "items", "recipient", "status", "subtotal", "total", "user"]` | `["coupon_code", "discount", "id", "items", "recipient", "status", "subtotal", "total"]` | `["coupon_code", "created_on", "discount", "id", "items", "recipient", "status", "subtotal", "total", "user"]` | VÊNH |
| Giỏ 101 dòng: [được nhận, HTTP] | `[true, 200]` | `[false, 400]` | `[true, 200]` | VÊNH |
| Xem đơn với id không phải số: [mã lỗi, HTTP] | `["NOT_FOUND", 404]` | `["ORDER_NOT_FOUND", 404]` | `["ORDER_NOT_FOUND", 404]` | VÊNH |
| Body quá lớn: [mã lỗi, HTTP] | `["PAYLOAD_TOO_LARGE", 413]` | `["BODY_TOO_LARGE", 413]` | `["PAYLOAD_TOO_LARGE", 413]` | VÊNH |

Tổng: 11 điểm vênh, trong đó 0 điểm test quyết được, 11 điểm cần người tích hợp quyết. Còn 0 điểm chưa quyết. Xem [DECISION.md](DECISION.md).

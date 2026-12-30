# M03 · Quyết định gộp

Sinh bằng `run.py report` từ `outputs/checks.json` và `decisions.json`. Muốn đổi thì sửa `decisions.json`.

**Người tích hợp:** BrianHo

**Trạng thái:** đã quyết mọi điểm vênh; bản gộp đạt 14/14 điểm có nguồn, lệch quyết định ở 0 điểm

Hai đề xuất: [A](outputs/a/API.md), [B](outputs/b/API.md). Bằng chứng từng điểm: [RESULT.md](RESULT.md).

| Mã | Điểm vênh | A | B | Quyết định | Ai quyết | Lý do | Bản gộp |
| --- | --- | --- | --- | --- | --- | --- | --- |
| http-ma-loi | Mã HTTP khi kiểm tra mã [sai, hết hạn, hết lượt, chưa đủ đơn] | `[422, 422, 409, 422]` | `[422, 422, 422, 422]` | `[422, 422, 409, 422]` | người tích hợp | Chọn A. Hết lượt là xung đột với trạng thái hiện tại, nên dùng 409 giống OUT_OF_STOCK và NOT_PENDING. Các lỗi mã còn lại giữ 422. | khớp |
| thu-tu-loi | Mã vừa hết lượt vừa chưa đủ mức tối thiểu: báo lỗi nào | `EXHAUSTED` | `MIN_ORDER` | `EXHAUSTED` | người tích hợp | Chọn A. Báo hết lượt trước, tránh việc khách mua thêm cho đủ mức tối thiểu rồi mới biết mã hết lượt. | khớp |
| truong-ma | Tên trường mã khi kiểm tra: [gửi lên, trả về] | `[["code"], ["code"]]` | `[["coupon_code"], ["coupon_code"]]` | `[["coupon_code"], ["coupon_code"]]` | người tích hợp | Chọn B. coupon_code trùng tên với trường khi đặt hàng và trong đơn, client chỉ cần nhớ một tên. | khớp |
| san-pham-la | Sản phẩm không tồn tại: [mã lỗi, HTTP] | `["UNKNOWN_PRODUCT", 422]` | `["PRODUCT_NOT_FOUND", 422]` | `["PRODUCT_NOT_FOUND", 422]` | người tích hợp | Chọn B. Cùng kiểu đặt tên với ORDER_NOT_FOUND và CODE_NOT_FOUND. | khớp |
| truong-them-loi | Trường thêm trong lỗi [sản phẩm lạ, hết kho, chưa đủ đơn, không PENDING] | `[["product_id"], ["available", "product_id"], ["min_order", "subtotal"], ["status"]]` | `[[], [], [], []]` | `[["product_id"], ["available", "product_id"], ["min_order", "subtotal"], ["status"]]` | người tích hợp | Chọn A. Client hiện được còn thiếu bao nhiêu hoặc còn mấy cái mà không phải tách chuỗi message. | khớp |
| truong-thanh-toan | Tên trường cách thanh toán trong đơn | `payment_method` | `payment.method` | `payment_method` | người tích hợp | Chọn A. Trùng tên với trường gửi lên khi đặt hàng. | khớp |
| thanh-toan-don-cu | Cách thanh toán của đơn cũ không có dữ liệu này | `null` | `COD` | `null` | người tích hợp | Chọn A. Đơn cũ không có dữ liệu này, trả null thay vì tự coi là COD. | khớp |
| truong-don | Các trường khác trong đơn | `["coupon_code", "created_on", "discount", "id", "items", "recipient", "status", "subtotal", "total", "user"]` | `["coupon_code", "discount", "id", "items", "recipient", "status", "subtotal", "total"]` | `["coupon_code", "created_on", "discount", "id", "items", "recipient", "status", "subtotal", "total", "user"]` | người tích hợp | Chọn A. Khách xem được ngày đặt (created_on). | khớp |
| nhieu-dong | Giỏ 101 dòng: [được nhận, HTTP] | `[true, 200]` | `[false, 400]` | `[true, 200]` | người tích hợp | Chọn A. Đề không đặt giới hạn số dòng, body đã bị chặn ở 64 KB. | khớp |
| id-chu | Xem đơn với id không phải số: [mã lỗi, HTTP] | `["NOT_FOUND", 404]` | `["ORDER_NOT_FOUND", 404]` | `["ORDER_NOT_FOUND", 404]` | người tích hợp | Chọn B. Client chỉ cần xử lý một mã cho mọi trường hợp không thấy đơn. | khớp |
| body-lon | Body quá lớn: [mã lỗi, HTTP] | `["PAYLOAD_TOO_LARGE", 413]` | `["BODY_TOO_LARGE", 413]` | `["PAYLOAD_TOO_LARGE", 413]` | người tích hợp | Chọn A. Gần tên chuẩn của HTTP 413. | khớp |

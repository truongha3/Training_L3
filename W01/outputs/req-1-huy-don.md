# Test case: req-1-huy-don

| Yêu cầu | Nội dung | Trích từ ticket |
| --- | --- | --- |
| R1 | Từ trang /order-history, khách mở được trang chi tiết đơn hàng. | Từ `/order-history` mở được trang chi tiết |
| R2 | Trang chi tiết đơn hiển thị sản phẩm của đơn. | trang chi tiết: sản phẩm |
| R3 | Trang chi tiết đơn hiển thị thông tin người nhận. | người nhận |
| R4 | Trang chi tiết đơn hiển thị thông tin thanh toán. | thanh toán |
| R5 | Trang chi tiết đơn hiển thị trạng thái đơn. | trạng thái |
| R6 | Khách hủy được đơn ở trạng thái PENDING; đơn ở trạng thái khác không hủy được. | Chỉ hủy được đơn `PENDING` |
| R7 | Sau khi hủy, trạng thái đơn chuyển thành CANCELLED. | hủy xong đơn thành `CANCELLED` |
| R8 | Khi hủy đơn, tồn kho được hoàn lại đúng một lần. | tồn kho và số đã bán được hoàn lại đúng một lần |
| R9 | Khi hủy đơn, số đã bán được hoàn lại đúng một lần. | số đã bán được hoàn lại đúng một lần |
| R10 | Khách không xem được đơn của người khác. | Không xem hoặc hủy được đơn của người khác. |
| R11 | Khách không hủy được đơn của người khác. | hủy được đơn của người khác |

| Test | Yêu cầu | Given | When | Then |
| --- | --- | --- | --- | --- |
| T1 | R1 | Khách A đã đăng nhập, có đơn DH001 của mình | Ở /order-history, khách mở chi tiết đơn DH001 | Trang chi tiết của đúng đơn DH001 được mở |
| T2 | R2 | Đơn DH001 của khách A gồm 2 Áo thun và 1 Quần jean | Khách A mở chi tiết đơn DH001 | Trang hiển thị các sản phẩm của đơn: Áo thun và Quần jean |
| T3 | R3 | Đơn DH001 có người nhận Nguyễn Văn An, SĐT 0901234567, địa chỉ 12 Lê Lợi | Khách mở chi tiết đơn DH001 | Trang hiển thị thông tin người nhận khớp với dữ liệu của đơn DH001 |
| T4 | R4 | Đơn DH001 thanh toán COD, tổng tiền 500.000đ | Khách mở chi tiết đơn DH001 | Trang hiển thị thông tin thanh toán khớp với dữ liệu của đơn DH001 |
| T5 | R5 | Đơn DH001 đang ở trạng thái PENDING | Khách mở chi tiết đơn DH001 | Trang hiển thị trạng thái của đơn là PENDING |
| T6 | R6 | Khách A có đơn DH001 ở trạng thái PENDING | Khách A hủy đơn DH001 | Hủy thành công, đơn DH001 không còn ở trạng thái PENDING |
| T7 | R6 | Khách A có các đơn ở mọi trạng thái khác PENDING, gồm cả CANCELLED | Khách A gửi yêu cầu hủy từng đơn, kể cả gọi trực tiếp ngoài giao diện | Mọi yêu cầu đều không hủy được; trạng thái, tồn kho và số đã bán giữ nguyên |
| T8 | R7 | Đơn DH001 của khách A đang PENDING | Khách A hủy đơn rồi tải lại trang chi tiết | Trạng thái đơn DH001 là CANCELLED |
| T9 | R8 | Sản phẩm P1 tồn kho 10; đơn PENDING của khách A có 2 P1 | Khách A hủy đơn | Tồn kho P1 là 12 |
| T10 | R8 | Sản phẩm P1 tồn kho 10; đơn PENDING có 2 P1 | Gửi đồng thời hai yêu cầu hủy đơn, sau đó gửi thêm một yêu cầu hủy nữa | Tồn kho P1 là 12, không phải 14 hay 16 |
| T11 | R9 | Sản phẩm P1 có số đã bán 5; đơn PENDING của khách A có 2 P1 | Khách A hủy đơn | Số đã bán của P1 là 3 |
| T12 | R9 | Sản phẩm P1 có số đã bán 5; đơn PENDING có 2 P1 | Gửi đồng thời hai yêu cầu hủy đơn, sau đó gửi thêm một yêu cầu hủy nữa | Số đã bán của P1 là 3, không bị trừ thêm |
| T13 | R10 | Khách A đã đăng nhập; đơn DH002 thuộc khách B | Khách A truy cập trực tiếp trang chi tiết DH002 bằng URL hoặc mã đơn | Khách A không nhận được dữ liệu sản phẩm, người nhận, thanh toán hay trạng thái của DH002 |
| T14 | R11 | Khách A đã đăng nhập; đơn DH002 của khách B đang PENDING, có 2 P1 | Khách A gửi trực tiếp yêu cầu hủy đơn DH002 | Đơn DH002 vẫn PENDING; tồn kho và số đã bán của P1 không đổi |

Góp ý nhẹ của bước review, chưa sửa:

- T9: Đơn chỉ có một sản phẩm nên không phát hiện được lỗi chỉ hoàn tồn kho cho dòng sản phẩm đầu tiên; nên dùng đơn có ít nhất hai sản phẩm với số lượng khác nhau.
- T11: Đơn chỉ có một sản phẩm nên không phát hiện được lỗi chỉ hoàn số đã bán cho dòng sản phẩm đầu tiên; nên dùng đơn có ít nhất hai sản phẩm với số lượng khác nhau.

# Test case: req-1-huy-don

| Yêu cầu | Nội dung | Trích từ ticket |
| --- | --- | --- |
| R1 | Từ trang /order-history, khách mở được trang chi tiết đơn hàng. | Từ `/order-history` mở được trang chi tiết |
| R2 | Trang chi tiết đơn hàng hiển thị sản phẩm của đơn. | trang chi tiết: sản phẩm |
| R3 | Trang chi tiết đơn hàng hiển thị thông tin người nhận. | người nhận |
| R4 | Trang chi tiết đơn hàng hiển thị thông tin thanh toán. | thanh toán |
| R5 | Trang chi tiết đơn hàng hiển thị trạng thái đơn. | thanh toán, trạng thái |
| R6 | Khách hủy được đơn của mình đang ở trạng thái PENDING. | Chỉ hủy được đơn `PENDING` |
| R7 | Đơn không ở trạng thái PENDING thì không hủy được. | Chỉ hủy được đơn `PENDING` |
| R8 | Sau khi hủy, trạng thái đơn chuyển thành CANCELLED. | hủy xong đơn thành `CANCELLED` |
| R9 | Sau khi hủy đơn, tồn kho được hoàn lại đúng một lần. | tồn kho và số đã bán được hoàn lại đúng một lần |
| R10 | Sau khi hủy đơn, số đã bán được hoàn lại đúng một lần. | số đã bán được hoàn lại đúng một lần |
| R11 | Khách không xem được đơn của người khác. | Không xem hoặc hủy được đơn của người khác. |
| R12 | Khách không hủy được đơn của người khác. | Không xem hoặc hủy được đơn của người khác. |

| Test | Yêu cầu | Given | When | Then |
| --- | --- | --- | --- | --- |
| T1 | R1 | Khách A đã đăng nhập, có đơn #1001 trong danh sách ở /order-history | Khách A chọn mở chi tiết đơn #1001 | Trang chi tiết của đúng đơn #1001 được mở |
| T2 | R2 | Đơn #1001 của khách A gồm 2 áo thun và 1 quần jean | Khách A mở trang chi tiết đơn #1001 | Trang hiển thị sản phẩm áo thun và quần jean của đơn |
| T3 | R3 | Đơn #1001 có người nhận Nguyễn Văn B, SĐT 0901234567, địa chỉ 12 Lê Lợi | Khách A mở trang chi tiết đơn #1001 | Trang hiển thị thông tin người nhận của đơn #1001 (Nguyễn Văn B) |
| T4 | R4 | Đơn #1001 thanh toán COD, tổng tiền 500.000đ | Khách A mở trang chi tiết đơn #1001 | Trang hiển thị thông tin thanh toán đúng với đơn #1001 |
| T5 | R5 | Đơn #1001 đang ở trạng thái PENDING | Khách A mở trang chi tiết đơn #1001 | Trang hiển thị trạng thái của đơn là PENDING |
| T6 | R6 | Khách A có đơn #1001 ở trạng thái PENDING | Khách A hủy đơn #1001 | Việc hủy thành công; tải lại trang thì đơn #1001 không còn ở PENDING mà đã được hủy |
| T7 | R7 | Khách A có các đơn ở mọi trạng thái khác PENDING (ví dụ CANCELLED và mọi trạng thái khác của hệ thống) | Khách A thử hủy từng đơn, kể cả gửi yêu cầu hủy trực tiếp không qua giao diện | Không đơn nào bị hủy; trạng thái, tồn kho và số đã bán giữ nguyên |
| T8 | R8 | Khách A có đơn #1001 ở trạng thái PENDING | Khách A hủy đơn #1001 rồi tải lại trang chi tiết | Trạng thái đơn #1001 là CANCELLED |
| T9 | R9 | Sản phẩm P có tồn kho 8; đơn PENDING #1001 mua 2 sản phẩm P | Khách A hủy đơn #1001 | Tồn kho của P là 10 |
| T10 | R9 | Sản phẩm P có tồn kho 8; đơn PENDING #1001 mua 2 sản phẩm P | Gửi hai yêu cầu hủy đơn #1001 đồng thời, sau đó gửi thêm một lần nữa | Tồn kho của P là 10, không phải 12 hay 14 |
| T11 | R10 | Sản phẩm P có số đã bán 5; đơn PENDING #1001 mua 2 sản phẩm P | Khách A hủy đơn #1001 | Số đã bán của P là 3 |
| T12 | R10 | Sản phẩm P có số đã bán 5; đơn PENDING #1001 mua 2 sản phẩm P | Gửi hai yêu cầu hủy đơn #1001 đồng thời, sau đó gửi thêm một lần nữa | Số đã bán của P là 3, không phải 1 hay thấp hơn |
| T13 | R11 | Khách A đã đăng nhập; đơn #2002 thuộc khách B | Khách A truy cập trực tiếp trang chi tiết đơn #2002 bằng URL hoặc yêu cầu dữ liệu đơn này | Khách A không nhận được sản phẩm, người nhận, thanh toán hay trạng thái nào của đơn #2002 |
| T14 | R12 | Khách A đã đăng nhập; đơn #2002 của khách B đang PENDING, mua 2 sản phẩm P (tồn kho 8, đã bán 5) | Khách A gửi trực tiếp yêu cầu hủy đơn #2002 | Đơn #2002 vẫn PENDING; tồn kho P vẫn 8, số đã bán vẫn 5 |

Góp ý nhẹ của bước review, chưa sửa:

- T3: Given có tên, SĐT và địa chỉ người nhận nhưng then chỉ đối chiếu tên, nên trang thiếu hoặc sai SĐT, địa chỉ vẫn có thể được chấm đạt.
- T4: Then chỉ ghi "thông tin thanh toán đúng với đơn" mà không nêu giá trị cần đối chiếu (COD, 500.000đ theo given), nên người test không có tiêu chí đạt/không đạt rõ ràng.

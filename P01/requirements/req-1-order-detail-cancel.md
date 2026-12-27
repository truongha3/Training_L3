# REQ-1: Khách xem chi tiết và tự hủy đơn

**Là** khách hàng, **tôi muốn** xem chi tiết và hủy đơn của mình **để** không phải liên hệ admin.

- Từ `/order-history` mở được trang chi tiết: sản phẩm, người nhận, thanh toán, trạng thái.
- Chỉ hủy được đơn `PENDING`; hủy xong đơn thành `CANCELLED`, tồn kho và số đã bán được hoàn lại đúng một lần.
- Không xem hoặc hủy được đơn của người khác.

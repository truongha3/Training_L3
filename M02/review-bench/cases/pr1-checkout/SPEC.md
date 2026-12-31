# Đặt hàng
- R1. Đơn có từ 1 đến 20 dòng hàng, mỗi dòng số lượng từ 1 đến 5.
- R2. Giá lấy từ database lúc đặt, không lấy từ request.
- R3. Miễn phí giao khi tiền hàng sau giảm giá từ 2.000.000 trở lên. Dưới mức đó phí 30.000.
- R4. Mã giảm giá hết hiệu lực sau hết ngày `expiresOn`: đúng ngày đó vẫn dùng được.
- R5. Mỗi khách dùng một mã tối đa một lần.
- R6. Trừ kho và tạo đơn phải cùng thành công hoặc cùng không. Kho không được âm khi nhiều người đặt cùng lúc.
- R7. Email xác nhận chỉ gửi sau khi đơn đã lưu chắc chắn. Gửi hỏng không làm hỏng đơn.
- R8. Khách chỉ xem được đơn của mình. Không ghi số điện thoại, địa chỉ vào log.
- R9. Request lặp lại cùng `requestId` trả về đơn cũ, không tạo đơn mới.

# Hoàn tiền
- R1. Chỉ hoàn đơn đã giao (DELIVERED), trong 7 ngày kể từ `deliveredAt`, tính cả ngày thứ 7.
- R2. Tổng các lần hoàn của một đơn không vượt số tiền khách đã trả.
- R3. Từ 5.000.000 trở lên phải có quản lý duyệt, người duyệt khác người tạo.
- R4. Gọi cổng thanh toán với khoá chống trùng cố định theo từng yêu cầu hoàn. Thử lại tối đa 3 lần, chỉ khi lỗi mạng hoặc 5xx.
- R5. Cổng trả lỗi thì yêu cầu ở trạng thái FAILED, không ghi là đã hoàn.
- R6. Tiền là số nguyên đồng. Hoàn theo tỷ lệ thì làm tròn xuống.
- R7. Khoá API và số thẻ không được ghi vào log hay mã nguồn.
- R8. Webhook của cổng phải kiểm chữ ký trước khi xử lý, và xử lý lặp lại không được đổi kết quả.

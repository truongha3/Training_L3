# Tìm và xuất đơn hàng cho nhân viên
- R1. Nhân viên chỉ thấy đơn của cửa hàng mình. Quản lý vùng thấy mọi cửa hàng trong vùng.
- R2. Lọc theo khoảng ngày `from` đến `to`, tính cả hai ngày, theo giờ Việt Nam.
- R3. Trang đầu là 1, mỗi trang tối đa 100 dòng.
- R4. Sắp xếp theo `createdAt` hoặc `total`, mặc định `createdAt` giảm dần.
- R5. File CSV mã UTF-8, giá trị có dấu phẩy, dấu nháy hoặc xuống dòng phải được bọc đúng chuẩn. Ô bắt đầu bằng `=`, `+`, `-`, `@` phải được vô hiệu hoá.
- R6. Số điện thoại trong file chỉ hiện 3 số cuối.
- R7. Xuất được 500.000 đơn mà không giữ hết trong bộ nhớ.
- R8. File xuất chỉ người tạo tải được, xoá sau 24 giờ.
- R9. Doanh thu chỉ tính đơn PAID, SHIPPED, DONE.

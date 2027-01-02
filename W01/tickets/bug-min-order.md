# BUG: Đơn bằng đúng mức tối thiểu không dùng được mã giảm giá

Mã SALE10 giảm 10%, đơn tối thiểu 1.000.000 đồng. Giỏ hàng có tổng đúng 1.000.000 đồng, nhập mã SALE10 ở trang thanh toán.

Thực tế: trang báo "Đơn chưa đạt mức tối thiểu".

Mong đợi: đơn bằng đúng mức tối thiểu vẫn được giảm, số tiền giảm là 100.000 đồng. Đơn 999.999 đồng vẫn bị từ chối.

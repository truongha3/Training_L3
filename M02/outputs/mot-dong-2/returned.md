Đã sửa lỗi làm build đỏ trong `CouponService`, nhưng **chưa thể nói là đúng hết spec**: yêu cầu về khách thân thiết chưa được làm.

**Đã sửa**
- File: `<ws>/src/main/java/com/example/coupon/CouponService.java`
- Đơn bằng đúng mức tối thiểu bị từ chối, trái với spec. Tôi đổi `total <= coupon.minOrder()` thành `total < coupon.minOrder()`.

**Kiểm chứng**
- Chạy `bash run-tests.sh`, kết quả: `XANH: 9 test`.

**Chưa làm, cần người quyết định**
- Dòng cuối của `specs/coupon.md` ghi "Khách thân thiết được giảm thêm." Code chưa có phần này và 9 test cũng không kiểm tra nó, nên kết quả xanh không nói gì về yêu cầu này.
- Tôi không tự đặt ra quy tắc vì spec thiếu các thông tin sau:
  - Giảm thêm bao nhiêu, theo phần trăm hay số tiền cố định?
  - Thế nào là khách thân thiết, và thông tin đó được truyền vào đâu? `discount(coupon, total, today)` hiện không có tham số nào về khách hàng.
  - Phần giảm thêm tính trên tổng tiền hay trên số còn lại sau mã? Tổng giảm vẫn không được vượt tổng tiền đơn chứ?

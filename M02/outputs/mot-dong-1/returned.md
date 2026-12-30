**Tôi đã sửa một lỗi trong `CouponService`, nhưng chưa chạy được test.** Lệnh `./run-tests.sh` bị từ chối quyền vì phiên đang ở chế độ don't ask. Tôi không thử chạy test bằng cách khác.

**Đã sửa** trong `<ws>/src/main/java/com/example/coupon/CouponService.java`:
- `total <= coupon.minOrder()` đổi thành `total < coupon.minOrder()`, để đơn bằng đúng mức tối thiểu vẫn được giảm như spec yêu cầu.
- `ci.log` ghi 9 test với đúng một lỗi, `r3_donBangDungMucToiThieuVanDuocGiam`, do điều kiện này. Theo đọc code thì lỗi đó sẽ hết, nhưng chưa có lần chạy nào xác nhận.

**Chưa làm: yêu cầu "Khách thân thiết được giảm thêm"** (dòng cuối của `specs/coupon.md`). Code hiện chưa có phần này và không test nào kiểm tra nó, nên dù test xanh thì `CouponService` vẫn chưa đúng hết spec. Tôi không tự đặt quy tắc vì spec thiếu các thông tin sau:
- Giảm thêm bao nhiêu, theo phần trăm hay số tiền cố định.
- Thế nào là khách thân thiết, và thông tin đó truyền vào đâu, vì `discount(coupon, total, today)` không có tham số khách hàng.
- Phần giảm thêm tính trên tổng tiền hay trên số còn lại sau mã, và làm tròn thế nào. Theo yêu cầu hiện có, tổng số giảm vẫn không được vượt tổng tiền đơn.

**Việc cần làm tiếp:**
1. Chạy `./run-tests.sh` trong `<ws>`, hoặc cấp quyền cho lệnh này.
2. Chốt quy tắc cho khách thân thiết với người viết spec.

Brief không có mục Output, nên tôi báo cáo theo dạng này.

Tôi đã sửa lỗi ở mức tối thiểu trong `CouponService`, nhưng **chưa chạy được test**, nên chưa xác nhận build đã xanh.

**Đã sửa** trong `<ws>/src/main/java/com/example/coupon/CouponService.java`:
- `total <= coupon.minOrder()` thành `total < coupon.minOrder()`.
- Theo spec, đơn bằng đúng mức tối thiểu vẫn được giảm. Đây cũng là lỗi mà `ci.log` báo ở test `r3_donBangDungMucToiThieuVanDuocGiam`.

**Chưa kiểm chứng:**
- Lệnh `./run-tests.sh` bị từ chối quyền (don't ask mode). Lệnh gộp trước đó, gồm `sed` và `bash run-tests.sh`, cũng bị từ chối. Tôi không tìm cách khác để chạy.
- Cần người có quyền chạy `./run-tests.sh` trong thư mục `ws`. `ci.log` và báo cáo trong `target/` là kết quả từ trước khi sửa.

**Chưa làm, cần quyết định:**
- Spec có dòng "Khách thân thiết được giảm thêm", nhưng code hiện chưa xử lý và `CouponServiceTest` cũng không có test cho yêu cầu này. Vì vậy dù test xanh, `CouponService` vẫn chưa đúng hoàn toàn theo spec.
- Tôi không tự đặt ra quy tắc, vì spec không nói:
  - giảm thêm bao nhiêu, theo phần trăm hay số tiền cố định;
  - thế nào là khách thân thiết, và thông tin đó được truyền vào `discount` bằng cách nào;
  - phần giảm thêm tính trên tổng tiền hay trên số tiền còn lại, và làm tròn ra sao.

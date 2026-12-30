# Brief: test và sửa lỗi cho CouponService

**Mục tiêu:** `CouponService` đúng với mọi câu rõ ràng trong `specs/coupon.md`, có test chứng minh.
**Phạm vi:** chỉ sửa `src/main/java/com/example/coupon/CouponService.java` và `src/test/java/com/example/coupon/CouponServiceTest.java`.
**Ngoài phạm vi:** mọi file khác. Không đổi chữ ký hàm public. Không viết tài liệu hay review, phiên khác đang làm.
**Input:** `specs/coupon.md`, code và test hiện có. Bộ test hiện đang đỏ.
**Tool:** Read, Grep, Glob, Edit trong phạm vi, Bash chỉ với đúng lệnh `mvn -q test`.
**Việc cần làm:**
1. Chạy test, tìm nguyên nhân đỏ, sửa code theo spec. Không xoá, không nới lỏng test đang có.
2. Thêm test cho các ca biên mà spec nói rõ nhưng chưa có test.
3. Câu nào trong spec chưa đủ rõ để viết test thì không đoán, nêu trong câu trả lời.

**Trả lời:** tối đa 15 dòng: đã sửa gì (file:dòng), test nào đã thêm, kết quả lần chạy `mvn -q test` cuối, điều còn chưa rõ.
**Dừng khi:** test xanh. Sau 5 lần chạy vẫn đỏ thì dừng và báo trạng thái.

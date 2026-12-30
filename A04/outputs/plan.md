**Kế hoạch sửa CI đỏ.** Tôi chưa sửa gì. Tôi cũng không ghi được file kế hoạch vì công cụ Write bị tắt trong phiên này, nên kế hoạch chỉ nằm ở đây.

**Nguyên nhân:** `src/main/java/com/example/coupon/CouponService.java:11` dùng `<=`, nên đơn bằng đúng mức tối thiểu cũng bị từ chối. Lỗi ném ra ở dòng 12, làm test `r3_donBangDungMucToiThieuVanDuocGiam` (`CouponServiceTest.java:51`) hỏng.

`specs/coupon.md:7` ghi: "Đơn bằng đúng mức tối thiểu vẫn được giảm". Vậy test đúng, code sai.

**File sẽ sửa:** chỉ `CouponService.java`, một dòng.

Đoạn cũ:
```java
        if (total <= coupon.minOrder()) {
```

Đoạn mới:
```java
        if (total < coupon.minOrder()) {
```

**Cách kiểm:**
1. Chạy `mvn test`. Mong đợi 9 test, 0 failure, 0 error.
2. Ba test `r3_*` (trên, bằng và dưới mức tối thiểu) đều phải qua.
3. Chạy `git diff`. Chỉ có một dòng trên thay đổi, test và spec giữ nguyên.

**Cần người quyết (không chặn việc sửa CI):** `specs/coupon.md:9` ghi "Khách thân thiết được giảm thêm" nhưng thiếu các điểm sau:
- Mức giảm thêm là bao nhiêu, theo phần trăm hay số tiền.
- Nhận biết khách thân thiết bằng cách nào. `discount(coupon, total, today)` hiện không nhận thông tin khách.
- Cách cộng dồn và làm tròn. Trần "không vượt quá tổng tiền" có lẽ vẫn áp dụng, nhưng cần xác nhận.

Yêu cầu này chưa có code và chưa có test (`CouponServiceTest.java:73`). Vì vậy **CI xanh không có nghĩa là module đã đủ theo spec**. Tôi không đưa nó vào kế hoạch này.

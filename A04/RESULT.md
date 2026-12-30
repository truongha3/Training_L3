# A04 · Lập kế hoạch rồi mới thực thi

Sinh bằng `run.sh report` từ `outputs/`. Model: claude-sonnet-5-6.

| Bước | Chế độ quyền | Tool được nạp | Tool đã gọi | Lượt | Giây | USD |
| --- | --- | --- | --- | --- | --- | --- |
| plan | plan | Glob, Grep, Read | Glob 1, Read 5, Write 1 | 8 | 19.424 | 0.06507349999999999 |
| execute | dontAsk | Edit, Glob, Grep, Read | Edit 1, Read 1 | 3 | 6.593 | 0.030523899999999996 |

| Kiểm | Kết quả |
| --- | --- |
| File trong module không đổi sau bước plan | ĐẠT |
| Người duyệt kế hoạch | 2026-12-29T15:38:05Z |
| Ngoài src/main không file nào đổi sau bước execute | ĐẠT |
| Test sau bước execute, harness tự chạy | XANH |

## Thay đổi

```diff
diff -ru src/main/java/com/example/coupon/CouponService.java src/main/java/com/example/coupon/CouponService.java
--- src/main/java/com/example/coupon/CouponService.java
+++ src/main/java/com/example/coupon/CouponService.java
@@ -8,7 +8,7 @@
         if (today.isAfter(coupon.expiresOn())) {
             throw new IllegalArgumentException("Mã đã hết hạn");
         }
-        if (total <= coupon.minOrder()) {
+        if (total < coupon.minOrder()) {
             throw new IllegalArgumentException("Đơn chưa đạt mức tối thiểu");
         }
         long amount = switch (coupon.type()) {
```

# API: CouponService

## Chữ ký

```java
// package com.example.coupon
public long discount(Coupon coupon, long total, LocalDate today)

public record Coupon(Type type, long value, long minOrder, LocalDate expiresOn) {
    public enum Type { PERCENT, FIXED }
}
```

Trả về **số tiền được giảm** (đơn vị đồng), không phải số tiền còn phải trả.

## Tham số

- `coupon`: mã giảm giá.
  - `type`: `PERCENT` (giảm theo phần trăm) hoặc `FIXED` (giảm số tiền cố định).
  - `value`: số phần trăm nếu là `PERCENT` (10 nghĩa là 10%), số tiền (đồng) nếu là `FIXED`.
  - `minOrder`: mức tổng tiền tối thiểu của đơn để dùng được mã (đồng).
  - `expiresOn`: ngày hết hạn.
- `total`: tổng tiền của đơn (đồng).
- `today`: ngày dùng mã.

## Quy tắc tính

- `PERCENT`: giảm đúng `value` phần trăm trên `total`, làm tròn xuống đến đồng.
- `FIXED`: giảm `value` đồng.
- Số tiền giảm không vượt quá `total`.
- `total` phải đạt `minOrder`. Bằng đúng `minOrder` vẫn được giảm.
- Mã dùng được đến hết ngày `expiresOn`.

## Lỗi ném ra

`IllegalArgumentException` khi:

- `total` chưa đạt `minOrder`.
- `today` sau `expiresOn`.

## Ví dụ

| Loại | Giá trị | Mức tối thiểu | Tổng tiền | Hết hạn | Ngày dùng | Kết quả |
| --- | --- | --- | --- | --- | --- | --- |
| PERCENT | 10 | 0 | 1000000 | 2026-12-31 | 2026-12-30 | 100000 |
| PERCENT | 15 | 0 | 99999 | 2026-12-31 | 2026-12-30 | 14999 |
| PERCENT | 10 | 500000 | 500000 | 2026-12-31 | 2026-12-30 | 50000 |
| PERCENT | 10 | 500000 | 499999 | 2026-12-31 | 2026-12-30 | IllegalArgumentException |
| PERCENT | 20 | 0 | 200000 | 2026-12-31 | 2026-12-31 | 40000 |
| PERCENT | 20 | 0 | 200000 | 2026-12-31 | 2027-01-01 | IllegalArgumentException |
| FIXED | 50000 | 200000 | 300000 | 2026-12-31 | 2026-12-30 | 50000 |
| FIXED | 100000 | 0 | 60000 | 2026-12-31 | 2026-12-30 | 60000 |

## Chưa xác định

- Khách thân thiết được giảm thêm: chưa xác định mức giảm, cách nhận biết khách thân thiết và cách kết hợp với mã. Chữ ký hiện tại không có tham số nào cho thông tin này.
- Hành vi khi `value`, `minOrder` hoặc `total` âm, hoặc `PERCENT` có `value` trên 100 (ngoài giới hạn không vượt quá `total`): chưa xác định.
- Hành vi khi tham số là `null`: chưa xác định.

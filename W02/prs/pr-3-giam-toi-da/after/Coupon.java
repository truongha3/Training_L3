package com.example.shop.coupon;

import java.time.LocalDate;

/** percent từ 1 đến 100, maxDiscount lớn hơn 0, đã kiểm khi tạo mã. */
public record Coupon(int percent, long minOrder, long maxDiscount, LocalDate expiresOn) {
}

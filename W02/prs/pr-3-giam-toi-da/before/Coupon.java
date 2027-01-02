package com.example.shop.coupon;

import java.time.LocalDate;

/** percent từ 1 đến 100, đã kiểm khi tạo mã. */
public record Coupon(int percent, long minOrder, LocalDate expiresOn) {
}

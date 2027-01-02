package com.example.shop.coupon;

import java.time.LocalDate;

public class CouponService {

    public long discount(Coupon coupon, long total, LocalDate today) {
        if (today.isAfter(coupon.expiresOn())) {
            throw new IllegalArgumentException("Mã đã hết hạn");
        }
        if (total < coupon.minOrder()) {
            throw new IllegalArgumentException("Đơn chưa đạt mức tối thiểu");
        }
        long amount = total * coupon.percent() / 100;
        return Math.min(Math.min(amount, coupon.maxDiscount()), total);
    }
}

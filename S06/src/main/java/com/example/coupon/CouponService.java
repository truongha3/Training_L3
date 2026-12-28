package com.example.coupon;

import java.time.LocalDate;

public class CouponService {

    public long discount(Coupon coupon, long total, LocalDate today) {
        if (today.isAfter(coupon.expiresOn())) {
            throw new IllegalArgumentException("Mã đã hết hạn");
        }
        if (total <= coupon.minOrder()) {
            throw new IllegalArgumentException("Đơn chưa đạt mức tối thiểu");
        }
        long amount = switch (coupon.type()) {
            case PERCENT -> total * coupon.value() / 100;
            case FIXED -> coupon.value();
        };
        return Math.min(amount, total);
    }
}

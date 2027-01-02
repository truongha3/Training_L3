package com.example.shop.coupon;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.LocalDate;
import org.junit.jupiter.api.Test;

class CouponServiceTest {

    private static final LocalDate HET_HAN = LocalDate.of(2026, 12, 31);

    private final CouponService service = new CouponService();

    @Test
    void giamTheoPhanTram() {
        assertEquals(20_000, service.discount(new Coupon(10, 100_000, HET_HAN), 200_000, HET_HAN));
    }

    @Test
    void maHetHan_biTuChoi() {
        Coupon coupon = new Coupon(10, 100_000, HET_HAN);
        assertThrows(IllegalArgumentException.class,
                () -> service.discount(coupon, 200_000, HET_HAN.plusDays(1)));
    }
}

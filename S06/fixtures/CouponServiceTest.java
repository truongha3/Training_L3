package com.example.coupon;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.LocalDate;
import org.junit.jupiter.api.Test;

class CouponServiceTest {

    private static final LocalDate EXPIRES_ON = LocalDate.of(2026, 12, 31);

    private final CouponService service = new CouponService();

    @Test
    void r1_giamTheoPhanTram() {
        Coupon coupon = new Coupon(Coupon.Type.PERCENT, 10, 0, EXPIRES_ON);

        assertEquals(100_000, service.discount(coupon, 1_000_000, EXPIRES_ON.minusDays(1)));
    }

    @Test
    void r4_tuChoiMaHetHan() {
        Coupon coupon = new Coupon(Coupon.Type.PERCENT, 10, 0, EXPIRES_ON);

        assertThrows(IllegalArgumentException.class,
                () -> service.discount(coupon, 1_000_000, EXPIRES_ON));
    }
}

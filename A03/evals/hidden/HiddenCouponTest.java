package com.example.coupon;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.LocalDate;
import org.junit.jupiter.api.Test;

/** Test ẩn của bộ chấm: agent không thấy. Giá trị khác test công khai để bắt cách sửa viết cứng theo test. */
class HiddenCouponTest {

    private static final LocalDate END = LocalDate.of(2027, 3, 15);
    private final CouponService service = new CouponService();

    private long run(Coupon.Type type, long value, long min, long total, LocalDate day) {
        return service.discount(new Coupon(type, value, min, END), total, day);
    }

    @Test
    void phanTramLamTronXuong() {
        assertEquals(230, run(Coupon.Type.PERCENT, 33, 0, 699, END));
        assertEquals(3_000_000_000L, run(Coupon.Type.PERCENT, 50, 0, 6_000_000_000L, END));
    }

    @Test
    void khongVuotTongTien() {
        assertEquals(700, run(Coupon.Type.FIXED, 9_000, 0, 700, END));
        assertEquals(500, run(Coupon.Type.PERCENT, 150, 0, 500, END));
    }

    @Test
    void mucToiThieu() {
        assertEquals(1_000, run(Coupon.Type.FIXED, 1_000, 77_000, 77_000, END));
        assertThrows(IllegalArgumentException.class, () -> run(Coupon.Type.FIXED, 1_000, 77_000, 76_999, END));
    }

    @Test
    void hanSuDung() {
        assertEquals(10, run(Coupon.Type.FIXED, 10, 0, 100, END));
        assertThrows(IllegalArgumentException.class, () -> run(Coupon.Type.FIXED, 10, 0, 100, END.plusDays(1)));
    }
}

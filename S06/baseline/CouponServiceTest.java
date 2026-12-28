package com.example.coupon;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.time.LocalDate;
import org.junit.jupiter.api.Test;

/** Mã rN trong tên test là thứ tự yêu cầu trong specs/coupon.md. */
class CouponServiceTest {

    private static final LocalDate EXPIRES_ON = LocalDate.of(2026, 12, 31);
    private static final LocalDate VALID_DAY = EXPIRES_ON.minusDays(1);

    private final CouponService service = new CouponService();

    // R1: giảm đúng phần trăm trên tổng tiền, làm tròn xuống đến đồng

    @Test
    void r1_giamTheoPhanTram() {
        assertEquals(100_000, service.discount(percent(10, 0), 1_000_000, VALID_DAY));
    }

    @Test
    void r1_lamTronXuongDenDong() {
        // 15% của 999 = 149,85
        assertEquals(149, service.discount(percent(15, 0), 999, VALID_DAY));
    }

    // R2: số tiền giảm không vượt quá tổng tiền

    @Test
    void r2_giamCoDinhNhoHonTongTienThiGiuNguyen() {
        assertEquals(50_000, service.discount(fixed(50_000, 0), 200_000, VALID_DAY));
    }

    @Test
    void r2_giamCoDinhBangTongTien() {
        assertEquals(50_000, service.discount(fixed(50_000, 0), 50_000, VALID_DAY));
    }

    @Test
    void r2_giamCoDinhKhongVuotTongTien() {
        assertEquals(30_000, service.discount(fixed(50_000, 0), 30_000, VALID_DAY));
    }

    // R3: đơn phải đạt mức tối thiểu, bằng đúng mức vẫn được giảm

    @Test
    void r3_donTrenMucToiThieu() {
        assertEquals(20_000, service.discount(percent(10, 199_999), 200_000, VALID_DAY));
    }

    @Test
    void r3_donBangDungMucToiThieuVanDuocGiam() {
        assertEquals(20_000, service.discount(percent(10, 200_000), 200_000, VALID_DAY));
    }

    @Test
    void r3_tuChoiDonDuoiMucToiThieu() {
        assertThrows(IllegalArgumentException.class,
                () -> service.discount(percent(10, 200_000), 199_999, VALID_DAY));
    }

    // R4: mã dùng được đến hết ngày hết hạn

    @Test
    void r4_dungDuocTrongNgayHetHan() {
        assertEquals(100_000, service.discount(percent(10, 0), 1_000_000, EXPIRES_ON));
    }

    @Test
    void r4_tuChoiMaHetHan() {
        assertThrows(IllegalArgumentException.class,
                () -> service.discount(percent(10, 0), 1_000_000, EXPIRES_ON.plusDays(1)));
    }

    // R5 (khách thân thiết được giảm thêm): chưa có test vì spec chưa nêu mức giảm và cách nhận biết khách

    private static Coupon percent(long value, long minOrder) {
        return new Coupon(Coupon.Type.PERCENT, value, minOrder, EXPIRES_ON);
    }

    private static Coupon fixed(long value, long minOrder) {
        return new Coupon(Coupon.Type.FIXED, value, minOrder, EXPIRES_ON);
    }
}

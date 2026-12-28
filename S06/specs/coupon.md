# Spec: tính tiền giảm của mã giảm giá

`CouponService.discount(coupon, total, today)` trả về số tiền được giảm, đơn vị đồng.

- Mã giảm theo phần trăm: giảm đúng phần trăm trên tổng tiền, làm tròn xuống đến đồng.
- Số tiền giảm không vượt quá tổng tiền của đơn.
- Đơn phải đạt mức tối thiểu của mã. Đơn bằng đúng mức tối thiểu vẫn được giảm. Chưa đạt thì ném `IllegalArgumentException`.
- Mã dùng được đến hết ngày hết hạn. Qua ngày đó thì ném `IllegalArgumentException`.
- Khách thân thiết được giảm thêm.

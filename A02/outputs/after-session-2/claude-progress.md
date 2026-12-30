# Tiến độ

## Mục tiêu
Tách module coupon thành các phần nhỏ, không đổi hành vi.

## Đang làm
Không có.

## Đã xong
- F4: CouponServiceSpecTest, CouponValidatorTest (`bash check.sh F4` đạt).
- F3: DiscountCalculator (`bash check.sh F3` đạt).
- F1: CouponRejectedException (`bash check.sh F1` đạt).
- F2: CouponValidator (`bash check.sh F2` đạt).

## Quyết định
- Lỗi mới phải kế thừa IllegalArgumentException để code gọi cũ không hỏng.
- F3: dùng tiếp `DiscountCalculator.java` dở dang từ phiên trước (cùng công thức với CouponService), chỉ còn nối CouponService vào.

## Bước tiếp theo
Hết việc trong kế hoạch. Còn treo: yêu cầu "khách thân thiết được giảm thêm" trong specs/coupon.md chưa làm, vì spec chưa nêu mức giảm và cách nhận biết khách.

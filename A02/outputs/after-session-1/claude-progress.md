# Tiến độ

## Mục tiêu
Tách module coupon thành các phần nhỏ, không đổi hành vi.

## Đang làm
F3: tách tính tiền giảm sang DiscountCalculator.

## Đã xong
- F1: CouponRejectedException (`bash check.sh F1` đạt).
- F2: CouponValidator (`bash check.sh F2` đạt).

## Quyết định
- Lỗi mới phải kế thừa IllegalArgumentException để code gọi cũ không hỏng.

## Bước tiếp theo
F3.

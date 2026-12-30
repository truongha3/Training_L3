#!/usr/bin/env bash
# done_when của từng việc: kiểm cấu trúc code rồi chạy toàn bộ test. Dùng: bash check.sh F1
set -euo pipefail
cd "$(dirname "$0")"
m=src/main/java/com/example/coupon
t=src/test/java/com/example/coupon
fail() { echo "CHƯA ĐẠT $1: $2"; exit 1; }
case "${1:-}" in
  F1) grep -q "extends IllegalArgumentException" $m/CouponRejectedException.java || fail F1 "thiếu CouponRejectedException"
      ! grep -rq "new IllegalArgumentException" src/main || fail F1 "còn ném IllegalArgumentException" ;;
  F2) grep -q "minOrder" $m/CouponValidator.java || fail F2 "CouponValidator chưa kiểm mức tối thiểu"
      ! grep -qE "minOrder|expiresOn" $m/CouponService.java || fail F2 "CouponService còn tự kiểm" ;;
  F3) grep -q "PERCENT" $m/DiscountCalculator.java || fail F3 "DiscountCalculator chưa tính tiền giảm"
      ! grep -qE "PERCENT|FIXED|Math\.min" $m/CouponService.java || fail F3 "CouponService còn tự tính" ;;
  F4) [ ! -e $t/CouponServiceTest.java ] && [ -f $t/CouponServiceSpecTest.java ] || fail F4 "chưa đổi tên lớp test"
      grep -q "@Test" $t/CouponValidatorTest.java || fail F4 "thiếu CouponValidatorTest" ;;
  *) echo "Dùng: bash check.sh F1|F2|F3|F4"; exit 2 ;;
esac
mvn -q test > target-test.log 2>&1 || { tail -n 20 target-test.log; fail "$1" "test đỏ"; }
echo "ĐẠT $1"

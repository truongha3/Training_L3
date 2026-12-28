#!/usr/bin/env bash
# Đưa bài về trạng thái ban đầu để chạy lại: xoá log, báo cáo và trả lại code, test gốc.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf docs/test-report target
cp fixtures/CouponService.java src/main/java/com/example/coupon/CouponService.java
cp fixtures/CouponServiceTest.java src/test/java/com/example/coupon/CouponServiceTest.java
echo "Đã về trạng thái ban đầu"

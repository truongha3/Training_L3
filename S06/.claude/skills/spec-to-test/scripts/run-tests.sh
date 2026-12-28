#!/usr/bin/env bash
# Chạy một vòng test, lưu log đầy đủ và chỉ in phần tóm tắt.
# Dùng: bash run-tests.sh <TênClassTest>   (chạy từ thư mục gốc dự án)
set -euo pipefail
MAX=3
if [ $# -ne 1 ] || ! printf '%s' "$1" | grep -Eq '^[A-Za-z][A-Za-z0-9]*$'; then
  echo "TỪ CHỐI: cần đúng một tên class test, ví dụ: CouponServiceTest" >&2; exit 2
fi
LOGS=docs/test-report/logs
mkdir -p "$LOGS"
round=1
while [ -f "$LOGS/$1-round-$round.log" ]; do round=$((round + 1)); done
if [ "$round" -gt "$MAX" ]; then
  echo "TỪ CHỐI: đã đủ $MAX vòng. Ghi phần chưa xong vào báo cáo rồi dừng" >&2; exit 2
fi

log="$LOGS/$1-round-$round.log"
code=0
bash ./mvnw -B -ntp test -Dtest="$1" > "$log" 2>&1 || code=$?
echo "Vòng $round/$MAX, log: $log"
if [ "$code" = 0 ]; then
  grep -E 'Tests run:' "$log" | tail -n 1
  echo "KẾT QUẢ: tất cả xanh"
elif grep -q 'Tests run:' "$log"; then
  grep -E '^\[ERROR\] +[A-Za-z0-9]+\.[A-Za-z0-9_]+:' "$log" || true
  grep -E 'Tests run:' "$log" | tail -n 1
  echo "KẾT QUẢ: có test đỏ"
else
  grep -E '^\[ERROR\]' "$log" | head -n 8 || tail -n 8 "$log"
  echo "KẾT QUẢ: chưa chạy được test, xem lỗi ở trên"
fi
exit "$code"

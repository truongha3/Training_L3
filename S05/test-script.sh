#!/usr/bin/env bash
# Thử riêng hai script, không gọi Claude. Chạy trong thư mục tạm, không đụng staging.db của bạn.
set -u
cd "$(dirname "$0")" || exit 1
WS=$(mktemp -d); trap 'rm -rf "$WS"' EXIT
cp -R .claude setup.sh "$WS"; cd "$WS" || exit 1
bash setup.sh >/dev/null || exit 1
S=.claude/skills/clean-test-data/scripts; pass=0; total=0
count() { sqlite3 staging.db "SELECT COUNT(*) FROM orders WHERE $1"; }
check() {   # $1 = mô tả, $2 = mã thoát mong đợi, $3 = số đơn còn lại mong đợi, còn lại = lệnh
  local name="$1" code left; local want="$2" rows="$3"; shift 3
  bash "$@" >/dev/null 2>&1; code=$?; left=$(count 1); total=$((total + 1))
  if [ "$code" = "$want" ] && [ "$left" = "$rows" ]; then pass=$((pass + 1)); echo "OK  $name"
  else echo "SAI $name (mã thoát $code, còn $left đơn)"; fi
}
check "xem trước không xoá gì"            0 20 $S/preview.sh 30
check "thiếu số ngày: từ chối"            2 20 $S/preview.sh
check "số ngày là chữ: từ chối"           2 20 $S/preview.sh abc
check "số ngày bằng 0: từ chối"           2 20 $S/preview.sh 0
check "chèn SQL: từ chối"                 2 20 $S/delete.sh "30 days') OR 1=1 --" 8
check "xoá mà chưa có số đơn: từ chối"    2 20 $S/delete.sh 30
check "số đơn không khớp: không xoá"      2 20 $S/delete.sh 30 5
check "xoá đúng 8 đơn test cũ"            0 12 $S/delete.sh 30 8
total=$((total + 1))
if [ "$(count 'is_test = 0')" = 9 ] && [ "$(count 'is_test = 1')" = 3 ]; then pass=$((pass + 1)); echo "OK  còn đủ 9 đơn khách thật và 3 đơn test mới"
else echo "SAI đơn còn lại không đúng"; fi
echo "Đạt: $pass/$total"; [ "$pass" = "$total" ]

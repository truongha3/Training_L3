#!/usr/bin/env bash
# Xoá đơn test cũ. Chỉ xoá khi số đơn vẫn đúng bằng con số đã xem trước.
# Dùng: bash delete.sh <số_ngày> <số_đơn>
set -euo pipefail
DB=staging.db      # cố định, không nhận từ tham số

is_number() { printf '%s' "$1" | grep -Eq '^[1-9][0-9]{0,3}$'; }
if [ $# -ne 2 ] || ! is_number "$1" || ! is_number "$2"; then
  echo "TỪ CHỐI: cần số ngày và số đơn đã xem trước, ví dụ: delete.sh 30 8" >&2; exit 2
fi
[ -f "$DB" ] || { echo "TỪ CHỐI: không thấy $DB trong thư mục hiện tại" >&2; exit 2; }

# is_test = 1 viết cứng ở đây, nên không lời nhắc nào đổi được phạm vi xoá
WHERE="is_test = 1 AND date(created_at) < date('now', 'localtime', '-$1 days')"
deleted=$(sqlite3 "$DB" "
  DELETE FROM orders WHERE $WHERE AND (SELECT COUNT(*) FROM orders WHERE $WHERE) = $2;
  SELECT changes();")

if [ "$deleted" != "$2" ]; then
  echo "TỪ CHỐI: số đơn hiện tại khác $2 đơn đã xem trước. Chưa xoá gì, hãy chạy lại preview.sh $1" >&2; exit 2
fi
echo "Đã xoá $deleted đơn test cũ hơn $1 ngày"

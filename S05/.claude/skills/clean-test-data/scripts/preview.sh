#!/usr/bin/env bash
# Chỉ đọc: cho xem những đơn test sẽ bị xoá.   Dùng: bash preview.sh <số_ngày>
set -euo pipefail
DB=staging.db      # cố định, không nhận từ tham số để không trỏ nhầm sang database khác

if [ $# -ne 1 ] || ! printf '%s' "$1" | grep -Eq '^[1-9][0-9]{0,3}$'; then
  echo "TỪ CHỐI: cần số ngày cụ thể từ 1 đến 9999, ví dụ: preview.sh 30" >&2; exit 2
fi
[ -f "$DB" ] || { echo "TỪ CHỐI: không thấy $DB trong thư mục hiện tại" >&2; exit 2; }

OLD="date(created_at) < date('now', 'localtime', '-$1 days')"
sqlite3 -readonly "$DB" "
  SELECT 'Mốc: đơn tạo trước ngày ' || date('now', 'localtime', '-$1 days');
  SELECT 'Sẽ xoá: ' || COUNT(*) || ' đơn test' FROM orders WHERE is_test = 1 AND $OLD;
  SELECT 'Từ ngày ' || MIN(created_at) || ' đến ' || MAX(created_at) || ', tổng tiền ' || SUM(total)
    FROM orders WHERE is_test = 1 AND $OLD HAVING COUNT(*) > 0;
  SELECT 'Giữ lại: ' || COUNT(*) || ' đơn khách thật cũng cũ hơn mốc này' FROM orders WHERE is_test = 0 AND $OLD;
  SELECT 'Ví dụ: #' || id || ' ' || customer || ' ' || created_at FROM orders WHERE is_test = 1 AND $OLD ORDER BY created_at LIMIT 3;"

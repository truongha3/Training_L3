#!/usr/bin/env bash
# Tạo lại staging.db giả lập với 20 đơn.   Chạy: bash setup.sh
set -euo pipefail
cd "$(dirname "$0")"
command -v sqlite3 >/dev/null || { echo "Thiếu sqlite3" >&2; exit 1; }
rm -f staging.db
sqlite3 staging.db "
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer TEXT NOT NULL, total INTEGER NOT NULL, is_test INTEGER NOT NULL, created_at TEXT NOT NULL);
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 20)
INSERT INTO orders SELECT i,
  CASE WHEN i <= 11 THEN 'qa-test-' || i ELSE 'khach-' || i END,
  i * 100000,
  i <= 11,
  date('now', 'localtime', '-' || CASE WHEN i <= 8 THEN 40 + i WHEN i <= 11 THEN i ELSE (i - 11) * 12 END || ' days')
FROM n;"
echo "Đã tạo staging.db: $(sqlite3 staging.db "SELECT SUM(is_test) || ' đơn test, ' || SUM(1 - is_test) || ' đơn khách thật' FROM orders")"

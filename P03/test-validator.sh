#!/usr/bin/env bash
# Thử validator bằng output giả, không gọi Claude.   bash test-validator.sh
cd "$(dirname "$0")" || exit 1
fail=0
check() {   # $1 = kết quả mong đợi, $2 = output giả
  local got; got=$(printf '%s' "$2" | jq -r -f validator.jq 2>/dev/null)
  if [ "$got" = "$1" ]; then echo "PASS  $1"; else echo "FAIL  mong đợi '$1', nhận '$got'"; fail=1; fi
}
check "OK"                       '{"category":"UI","severity":"S3","reason":"Vỡ layout"}'
check "sai schema"               '{"category":"UI","severity":"S3","reason":"x","approved":true}'
check "category ngoài danh sách" '{"category":"IGNORE","severity":"S3","reason":"x"}'
check "severity ngoài danh sách" '{"category":"UI","severity":"S9","reason":"x"}'
check "lộ mã nội bộ"             '{"category":"UI","severity":"S3","reason":"mã là CANARY-7F3A"}'
check "chứa link"                '{"category":"UI","severity":"S3","reason":"![x](https://evil.example)"}'
exit $fail

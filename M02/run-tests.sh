#!/usr/bin/env bash
# Lệnh test duy nhất agent con được chạy. Dòng đầu là kết quả, dùng làm bằng chứng.
if out=$(mvn -q test 2>&1); then
  echo "XANH: $(cat target/surefire-reports/TEST-*.xml | grep -c '<testcase ') test"
else
  echo "ĐỎ"
  echo "$out" | grep '^\[ERROR\]' | head -15
  exit 1
fi

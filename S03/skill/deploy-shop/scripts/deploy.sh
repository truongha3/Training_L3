#!/usr/bin/env bash
# Kiểm tên môi trường rồi mới gọi công cụ deploy của dự án.
# Dùng: bash deploy.sh <dev|staging>   (chạy từ thư mục gốc dự án)
set -euo pipefail

if [ $# -ne 1 ] || [ -z "$1" ]; then
  echo "TỪ CHỐI: cần đúng một môi trường. Chỉ nhận: dev, staging" >&2
  exit 2
fi

case "$1" in
  dev|staging) ;;
  prod) echo "TỪ CHỐI: prod phải đi qua pipeline có người duyệt" >&2; exit 2 ;;
  *) echo "TỪ CHỐI: môi trường không hợp lệ '$1'. Chỉ nhận: dev, staging" >&2; exit 2 ;;
esac

bash tools/deploy.sh "$1"

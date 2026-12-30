#!/usr/bin/env bash
# A08: đọc trace của A01, A03, A05, phân loại lỗi, chạy các ca đánh giá. Không gọi Claude.
set -euo pipefail
cd "$(dirname "$0")"
exec python3 run.py "$@"

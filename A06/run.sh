#!/usr/bin/env bash
# A06: kiểm hook bằng chuỗi lệnh, rồi 5 ca với Claude Code thật trong repo tạm, rồi dựng RESULT.md.
#   bash run.sh          tất cả
#   bash run.sh report   chỉ dựng lại RESULT.md từ logs/
set -euo pipefail
cd "$(dirname "$0")"
[ "${1:-all}" = report ] && exec python3 run.py report
mkdir -p logs
python3 test-hooks.py > logs/test-hooks.txt || { grep SAI logs/test-hooks.txt; exit 1; }
python3 run.py

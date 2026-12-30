#!/usr/bin/env bash
# A03: tự kiểm bộ chấm, chạy mọi case 3 lần cho ba phiên bản harness (mặc định haiku), dựng RESULT.md.
#   bash run.sh          tất cả        bash run.sh report   chỉ dựng lại RESULT.md
#   K=5 JOBS=4 LAB_MODEL=sonnet bash run.sh   đổi số lần, số luồng, model
set -euo pipefail
cd "$(dirname "$0")"
[ "${1:-all}" = report ] && exec python3 run.py report
python3 run.py check
python3 run.py v1 > /dev/null
python3 run.py v2 > /dev/null
python3 run.py v3

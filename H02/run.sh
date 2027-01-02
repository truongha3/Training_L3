#!/usr/bin/env bash
# H02: bash run.sh          test, chạy 8 kịch bản thật, dựng RESULT.md
#      bash run.sh report   chỉ dựng lại RESULT.md từ logs/, không gọi Claude
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
command -v claude >/dev/null || { echo "Thiếu claude" >&2; exit 1; }
python3 -m unittest -q test_trace
python3 run.py "$@"

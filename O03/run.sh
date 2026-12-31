#!/usr/bin/env bash
# O03: test bằng model giả, chạy tổng hợp và vòng chấm–sửa, dựng RESULT.md.
# "bash run.sh report" chỉ dựng lại báo cáo. "bash run.sh --force" chạy lại từ đầu.
set -euo pipefail
cd "$(dirname "$0")"
for c in claude python3; do command -v "$c" >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done
python3 test_evaluate.py
python3 test_calibrate.py
exec python3 run.py "$@"

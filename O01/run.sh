#!/usr/bin/env bash
# O01: kiểm phần điều phối bằng test, chạy routing rồi orchestrator, dựng RESULT.md.
# "bash run.sh report" chỉ dựng lại báo cáo. "bash run.sh --force" chạy lại từ đầu.
set -euo pipefail
cd "$(dirname "$0")"
for c in claude python3; do command -v "$c" >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done
python3 test_orchestrator.py
exec python3 run.py "$@"

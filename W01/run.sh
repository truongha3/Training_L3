#!/usr/bin/env bash
# W01: kiểm cổng bằng model giả, rồi chạy mọi kịch bản với model thật và dựng RESULT.md.
# "bash run.sh report" chỉ dựng lại RESULT.md từ logs/, không gọi model.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
command -v python3 >/dev/null || { echo "Thiếu python3" >&2; exit 1; }
[ $# -eq 0 ] || exec python3 workflow.py "$@"
command -v claude >/dev/null || { echo "Thiếu claude" >&2; exit 1; }
python3 test_workflow.py
exec python3 workflow.py all

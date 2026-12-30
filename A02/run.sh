#!/usr/bin/env bash
# A02: chạy hai phiên thật trong repo git tạm rồi dựng RESULT.md. "bash run.sh report" chỉ dựng lại báo cáo.
set -euo pipefail
cd "$(dirname "$0")"
for c in claude mvn git python3; do command -v $c >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done
exec python3 run.py "$@"

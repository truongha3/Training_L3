#!/usr/bin/env bash
# H01: 24 ca thử quyền và giới hạn của Claude Code trên repo tạm, rồi dựng RESULT.md.
#   bash run.sh            tất cả
#   bash run.sh <ca>       chạy lại một ca, ví dụ: bash run.sh mode-plan
#   bash run.sh report     chỉ dựng lại RESULT.md từ outputs/
set -euo pipefail
cd "$(dirname "$0")"
for c in claude mvn git python3; do command -v "$c" >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done
exec python3 run.py "$@"

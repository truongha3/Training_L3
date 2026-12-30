#!/usr/bin/env bash
# M01: chạy 3 phiên Claude song song trên 3 worktree, gộp, chạy test chung, dựng RESULT.md.
# "bash run.sh report" chỉ dựng lại báo cáo từ outputs/.
set -euo pipefail
cd "$(dirname "$0")"
for c in claude git mvn java python3; do command -v "$c" >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done
exec python3 run.py "$@"

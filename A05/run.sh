#!/usr/bin/env bash
# A05: đo token trước và sau khi dọn (mặc định haiku, mỗi bên 3 lần). "bash run.sh report" chỉ dựng lại RESULT.md.
set -euo pipefail
cd "$(dirname "$0")"
exec python3 run.py "$@"

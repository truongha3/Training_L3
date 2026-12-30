#!/usr/bin/env bash
# M03: chưa có đề xuất thì chạy hai phiên thật, rồi test đối chiếu và dựng RESULT.md, DECISION.md.
# "bash run.sh check" chỉ chạy lại test. "bash run.sh report" chỉ dựng lại báo cáo.
set -euo pipefail
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Thiếu python3" >&2; exit 1; }
if [ $# -eq 0 ]; then
  if [ ! -d outputs/a ] && [ ! -d outputs/b ]; then
    command -v claude >/dev/null || { echo "Thiếu claude" >&2; exit 1; }
    python3 run.py propose
  fi
  set -- check
fi
exec python3 run.py "$@"

#!/usr/bin/env bash
# M02: thử bộ kiểm, giao brief cho agent con thật rồi dựng RESULT.md. "bash run.sh report" chỉ dựng lại báo cáo.
set -euo pipefail
cd "$(dirname "$0")"
for c in claude mvn python3; do command -v $c >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done
python3 test_contract.py
exec python3 run.py "$@"

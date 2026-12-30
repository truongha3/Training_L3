#!/usr/bin/env bash
# A01: chạy test vòng lặp (model giả), rồi 5 kịch bản với model thật, rồi dựng RESULT.md.
#   bash run.sh          tất cả (gọi Claude, mặc định haiku)
#   bash run.sh report   chỉ dựng lại RESULT.md từ logs/
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-all}" = all ]; then
  for c in claude mvn python3; do command -v $c >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done
  mkdir -p logs
  python3 test_agent.py > logs/unit-test.txt 2>&1 || { cat logs/unit-test.txt; exit 1; }
  pids=()
  for s in normal turns tokens timeout repeat; do python3 agent.py $s & pids+=($!); done
  for p in "${pids[@]}"; do wait "$p"; done
fi
python3 report.py

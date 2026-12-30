#!/usr/bin/env bash
# O02: kiểm bằng test, bơm lỗi vào tool và vào cả hệ (gọi Claude thật), dựng RESULT.md.
# "bash run.sh report" chỉ dựng lại báo cáo. "bash run.sh --force" chạy lại cả phần gọi Claude.
set -euo pipefail
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Thiếu python3" >&2; exit 1; }
[ -f ../O01/orchestrator.py ] || { echo "Thiếu ../O01, O02 dùng lại hệ của O01" >&2; exit 1; }
if [ "${1:-}" != report ]; then
  command -v claude >/dev/null || { echo "Thiếu claude" >&2; exit 1; }
  python3 test_retry.py
  python3 inject.py tool & tool=$!
  python3 inject.py triage "$@"
  wait "$tool"
fi
exec python3 inject.py report

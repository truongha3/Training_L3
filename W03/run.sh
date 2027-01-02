#!/usr/bin/env bash
# W03: kiểm bằng model giả, eval mọi phiên bản với model thật, soạn một bản nháp thật, diễn tập rollback, dựng RESULT.md.
# Không đăng gì lên GitHub. "bash run.sh <lệnh>" gọi thẳng một lệnh, ví dụ: bash run.sh status
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
for c in python3 git; do command -v $c >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done
[ $# -eq 0 ] || exec python3 release_notes.py "$@"
command -v claude >/dev/null || { echo "Thiếu claude" >&2; exit 1; }

python3 test_release_notes.py
tmp=$(mktemp -d); trap 'rm -r "$tmp"' EXIT
pids=()
for d in versions/*/; do
  v=$(basename "$d")
  python3 release_notes.py eval "$v" 4 > "$tmp/$v" 2>&1 & pids+=($!)
done
fail=0; for p in "${pids[@]}"; do wait "$p" || fail=1; done
cat "$tmp"/*
[ $fail = 0 ] || { echo "Eval lỗi" >&2; exit 1; }
# Lần đầu: bật lần lượt hai phiên bản cuối để có bản mà rollback. Sau đó đổi phiên bản bằng tay.
if [ ! -f state.json ]; then
  python3 release_notes.py promote 1.2.0
  python3 release_notes.py promote 1.3.0
fi
python3 release_notes.py draft v2026.12.29 09abd4f..47f16ce
python3 release_notes.py drill v2026.12.29 1a40c5f..47f16ce
exec python3 release_notes.py report

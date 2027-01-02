#!/usr/bin/env bash
# W02: kiểm timeout và bước gộp bằng model giả, rồi chạy mọi kịch bản với model thật và dựng RESULT.md.
# "bash run.sh report" chỉ dựng lại RESULT.md từ logs/, không gọi model.
# "bash run.sh only <tên>" chạy lại vài kịch bản, "bash run.sh range <base>...<head>" kiểm một khoảng commit.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
command -v python3 >/dev/null || { echo "Thiếu python3" >&2; exit 1; }
[ $# -eq 0 ] || exec python3 pr_check.py "$@"
command -v claude >/dev/null || { echo "Thiếu claude" >&2; exit 1; }
python3 test_pr_check.py
exec python3 pr_check.py all

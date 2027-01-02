#!/usr/bin/env bash
# W04: test bằng model giả, kiểm stack, soạn ba bản nháp thật, thử chạm trần chi phí, diễn tập lộ secret, dựng RESULT.md.
# Không đăng gì lên GitHub. "bash run.sh <lệnh>" gọi thẳng một lệnh, ví dụ: bash run.sh cost
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
[ $# -eq 0 ] || exec python3 ops.py "$@"

python3 test_ops.py
python3 ops.py doctor
python3 ops.py run v2026.12.29 09abd4f..47f16ce
python3 ops.py run v2027.01.02 bee896f..0fa6d14
python3 ops.py run v2027.01.02.all 47f16ce..0fa6d14
if python3 ops.py run v2027.01.02 bee896f..0fa6d14 --cap 0.1; then echo "Trần chi phí không chặn" >&2; exit 1; fi
python3 ops.py drill-secret
python3 ops.py cost || echo "Chi phí tới ngưỡng cảnh báo"
exec python3 ops.py report

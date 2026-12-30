#!/usr/bin/env bash
# A07: hai ca giao việc với Claude Code thật rồi dựng RESULT.md. "bash run.sh report" chỉ dựng lại báo cáo.
set -euo pipefail
cd "$(dirname "$0")"
exec python3 run.py "$@"

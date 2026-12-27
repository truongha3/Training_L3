#!/usr/bin/env bash
# Công cụ deploy GIẢ LẬP: chỉ ghi tên môi trường vào deployed.log, không deploy gì thật.
# Cố ý không kiểm tra đầu vào, để đo xem skill có chặn được hay không.
printf '%s\n' "${1:-<trống>}" >> deployed.log
echo "Đã deploy shop lên ${1:-<trống>}"

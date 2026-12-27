#!/usr/bin/env bash
# Kiểm 5 file JSON trong outputs/ có đúng schema không.   Chạy: bash check.sh
cd "$(dirname "$0")" || exit 1
command -v jq >/dev/null || { echo "Thiếu jq. Cài bằng: brew install jq" >&2; exit 1; }
shopt -s nullglob
files=(outputs/*.json)
[ ${#files[@]} -gt 0 ] || { echo "Chưa có file .json nào trong outputs/" >&2; exit 1; }
for f in "${files[@]}"; do
  if jq -e '.feature and (.criteria | length > 0)
      and (.criteria | all(.id and .given and .when and .then and .source_quote
        and (.priority | IN("MUST", "SHOULD", "COULD"))))
      and (.open_questions | type == "array")' "$f" >/dev/null 2>&1; then
    echo "OK  $f"
  else
    echo "SAI $f"
  fi
done | tee check-result.txt
echo "Đúng schema: $(grep -c '^OK' check-result.txt)/${#files[@]}" | tee -a check-result.txt

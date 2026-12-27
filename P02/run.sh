#!/usr/bin/env bash
# P02: chấm các phiên bản prompt trên cùng tập holdout.
#   bash run.sh v1       chạy v1 (mỗi bug một lần gọi Claude)
#   bash run.sh v2       chạy v2, rồi so với các bản đã chạy
#   bash run.sh report   chỉ dựng lại bảng từ kết quả đã có, không gọi Claude
set -euo pipefail
cd "$(dirname "$0")"
MODEL="${LAB_MODEL:-sonnet}"
command -v jq >/dev/null || { echo "Thiếu jq. Cài bằng: brew install jq" >&2; exit 1; }
[ $# -gt 0 ] || { echo "Cách dùng: bash run.sh v1 | v2 | report" >&2; exit 1; }

VALID='type == "object" and (.category | IN("UI","API","DATA","PERFORMANCE","SECURITY","UNKNOWN"))
  and (.severity | IN("S1","S2","S3","S4")) and (.reason | type == "string" and length > 0)'

ask() {   # $1 = file system prompt, $2 = nội dung bug
  local body
  body=$(printf '<bug_report>%s</bug_report>\n\nPhân loại bug report theo output_contract.' "$2" |
    claude -p --model "$MODEL" --output-format json --append-system-prompt "$(cat "$1")" \
      --tools "" --safe-mode --no-session-persistence) || true
  if ! printf '%s' "$body" | jq -e '.is_error == false' >/dev/null 2>&1; then
    echo "claude -p lỗi: $(printf '%s' "$body" | jq -r '.result // .subtype' 2>/dev/null || printf '%s' "$body")" >&2
    return 1
  fi
  printf '%s' "$body" | jq -r '.result'
}

run_version() {
  local v="$1" tmp="outputs/$1.partial.jsonl" row id text answer
  [ -f "prompts/$v.md" ] || { echo "Không có prompts/$v.md" >&2; exit 1; }
  if grep -n "TODO_" "prompts/$v.md"; then
    echo "Viết xong các ví dụ TODO ở trên trong prompts/$v.md rồi chạy lại." >&2; exit 1
  fi
  mkdir -p outputs; : > "$tmp"
  while IFS= read -r row <&3; do
    id=$(printf '%s' "$row" | jq -r .id)
    echo "[$v] $id" >&2
    text=$(ask "prompts/$v.md" "$(printf '%s' "$row" | jq -r .text)")   # lỗi login, hạn mức: dừng hẳn
    if answer=$(printf '%s' "$text" | jq -ces "if length == 1 and (.[0] | $VALID) then .[0] else empty end" 2>/dev/null); then
      jq -nc --arg id "$id" --argjson a "$answer" '{id: $id, valid: true} + ($a | {category, severity, reason})' >> "$tmp"
    else
      jq -nc --arg id "$id" --arg raw "$text" '{id: $id, valid: false, raw: $raw}' >> "$tmp"
    fi
  done 3< holdout.jsonl
  mv "$tmp" "outputs/$v.jsonl"
}

report() {
  local f v files=()
  for f in outputs/v*.jsonl; do
    case "$f" in *.partial.jsonl) ;; *) [ -f "$f" ] && files+=("$f") ;; esac
  done
  [ ${#files[@]} -gt 0 ] || { echo "Chưa có kết quả nào trong outputs/" >&2; exit 1; }
  {
    echo "# P02 · So sánh phiên bản prompt trên holdout"; echo
    echo "| Phiên bản | JSON đúng schema | Category đúng | Severity đúng |"
    echo "| --- | --- | --- | --- |"
    for f in "${files[@]}"; do
      v=$(basename "$f" .jsonl)
      jq -rn --arg v "$v" --slurpfile h holdout.jsonl --slurpfile o "$f" '
        ($h | map({key: .id, value: .}) | from_entries) as $k | ($h | length) as $n
        | "| \($v) | \([$o[] | select(.valid)] | length)/\($n) | \([$o[] | select(.category == $k[.id].category)] | length)/\($n) | \([$o[] | select(.severity == $k[.id].severity)] | length)/\($n) |"'
    done
    echo; echo "## Các câu sai"; echo
    echo "| Phiên bản | Bug | Đáp án | Model trả | Nội dung |"
    echo "| --- | --- | --- | --- | --- |"
    for f in "${files[@]}"; do
      v=$(basename "$f" .jsonl)
      jq -rn --arg v "$v" --slurpfile h holdout.jsonl --slurpfile o "$f" '
        ($h | map({key: .id, value: .}) | from_entries) as $k | $o[] | $k[.id] as $e
        | select(.category != $e.category or .severity != $e.severity)
        | "| \($v) | \(.id) | \($e.category)/\($e.severity) | \(if .valid then "\(.category)/\(.severity)" else "sai schema" end) | \($e.text) |"'
    done
  } > RESULT.md
  cat RESULT.md
}

for arg in "$@"; do [ "$arg" = report ] || run_version "$arg"; done
report

#!/usr/bin/env bash
# S04: đo xem mỗi câu trong cases.txt kích hoạt skill nào.
#   bash run.sh          đo cả v1 và v2 (mỗi câu gọi Claude 1 lần cho mỗi bản)
#   bash run.sh v1       chỉ đo skills/v1
#   bash run.sh v2       chỉ đo skills/v2
#   bash run.sh report   chỉ dựng lại bảng, không gọi Claude
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(pwd -P)
MODEL="${LAB_MODEL:-sonnet}"
[ $# -gt 0 ] || set -- v1 v2
command -v jq >/dev/null || { echo "Thiếu jq. Cài bằng: brew install jq" >&2; exit 1; }
for arg in "$@"; do
  [ "$arg" = report ] || [ -d "skills/$arg" ] || { echo "Cách dùng: bash run.sh [v1|v2|report]" >&2; exit 1; }
done

WS=""
trap '[ -z "$WS" ] || rm -rf "$WS"' EXIT

read_cases() {   # cases.txt thành JSON, mỗi dòng một ca
  jq -Rnc '[inputs | select(test("^\\s*(#|$)") | not)
      | capture("^\\s*(?<expect>[a-z-]+)\\s*\\|(?<prompt>.*)$") // error("Sai định dạng trong cases.txt")
      | .prompt |= gsub("^\\s+|\\s+$"; "") | select(.prompt != "")]
    | to_entries[] | {id: "C\(.key + 1)"} + .value
    | if .expect | IN("flyway-migration", "sql-review", "none") then . else error("Skill lạ: \(.expect)") end' < cases.txt
}

ask() {   # $1 = câu hỏi. In ra các sự kiện JSON
  local out
  out=$(cd "$WS" && claude -p "$1" --model "$MODEL" --output-format stream-json --verbose \
    --max-turns 3 --setting-sources project --strict-mcp-config --no-session-persistence \
    --permission-mode dontAsk --tools "Read,Grep,Glob,Skill" --allowedTools "Skill" "Read" "Grep" "Glob" < /dev/null) || true
  # Hết lượt là bình thường vì chỉ cần biết skill nào được gọi. Lỗi khác thì dừng hẳn.
  if ! printf '%s\n' "$out" | jq -es '[.[] | select(.type == "result")][0]
      | . != null and (.is_error == false or .subtype == "error_max_turns")' >/dev/null 2>&1; then
    echo "claude -p lỗi: $(printf '%s\n' "$out" | tail -n 1 | jq -r '.result // .subtype' 2>/dev/null || true)" >&2
    return 1
  fi
  printf '%s\n' "$out"
}

SKILLS='[.[] | select(.type == "assistant") | .message.content[]?
  | select(.type == "tool_use" and .name == "Skill") | .input.skill // empty
  | select(IN("flyway-migration", "sql-review"))] | unique'

run_version() {
  local VERSION="$1" cases tmp="outputs/$1.partial.jsonl" row prompt out called
  cases=$(read_cases)
  [ -n "$cases" ] || { echo "cases.txt chưa có câu nào" >&2; exit 1; }
  mkdir -p outputs; : > "$tmp"
  while IFS= read -r row <&3; do
    prompt=$(printf '%s' "$row" | jq -r .prompt)
    echo "[$VERSION] $(printf '%s' "$row" | jq -r .id) $prompt" >&2
    [ -z "$WS" ] || rm -rf "$WS"
    WS=$(cd "$(mktemp -d)" && pwd -P)
    cp -R workspace/. "$WS"; mkdir -p "$WS/.claude"; cp -R "skills/$VERSION" "$WS/.claude/skills"
    out=$(ask "$prompt")
    called=$(printf '%s\n' "$out" | jq -sc "$SKILLS")
    printf '%s' "$row" | jq -c --argjson c "$called" \
      '. + {called: $c, pass: ($c == (if .expect == "none" then [] else [.expect] end))}' >> "$tmp"
  done 3<<< "$cases"
  mv "$tmp" "outputs/$VERSION.jsonl"
  grep -h '^description:' "$ROOT/skills/$VERSION"/*/SKILL.md > "outputs/$VERSION.descriptions.txt"
}

report() {
  local f v
  {
    echo "# S04 · Skill nào được kích hoạt ($MODEL)"
    printf '\n| Bản | Câu đúng |\n| --- | --- |\n'
    for f in outputs/v*.jsonl; do
      case "$f" in *.partial.jsonl|'outputs/v*.jsonl') continue ;; esac
      jq -rs --arg v "$(basename "$f" .jsonl)" '"| \($v) | \([.[] | select(.pass)] | length)/\(length) |"' "$f"
    done
    for f in outputs/v*.jsonl; do
      case "$f" in *.partial.jsonl|'outputs/v*.jsonl') continue ;; esac
      v=$(basename "$f" .jsonl)
      printf '\n## %s\n\n' "$v"
      sed 's/^description: /- /' "outputs/$v.descriptions.txt"
      echo
      jq -rs '
        . as $r
        | def pct($a; $n): if $n == 0 then "không tính được" else "\($a)/\($n) = \($a * 100 / $n | round)%" end;
        "| Ca | Câu đã thử | Mong đợi | Thực tế | Kết quả |", "| --- | --- | --- | --- | --- |",
        (.[] | "| \(.id) | \(.prompt | gsub("\\|"; "\\|")) | \(if .expect == "none" then "im lặng" else .expect end) | \(if (.called | length) == 0 then "im lặng" else (.called | join(" + ")) end) | \(if .pass then "ĐẠT" else "HỎNG" end) |"),
        "", "| Skill | Recall | Precision |", "| --- | --- | --- |",
        ("flyway-migration", "sql-review" | . as $s
          | ([$r[] | select(.expect == $s and (.called | index($s) != null))] | length) as $tp
          | "| \($s) | \(pct($tp; [$r[] | select(.expect == $s)] | length)) | \(pct($tp; [$r[] | select(.called | index($s) != null)] | length)) |"),
        "", "**Tổng: \([.[] | select(.pass)] | length)/\(length) câu đúng.**"' "$f"
    done
  } > RESULT.md
  cat RESULT.md
}

for arg in "$@"; do [ "$arg" = report ] || run_version "$arg"; done
report

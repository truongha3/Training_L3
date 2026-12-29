#!/usr/bin/env bash
# S02: trace nạp skill spring-review (S01) theo 3 tầng, và đo kích thước SKILL.md.
#   bash run.sh          gọi Claude 3 lần rồi dựng RESULT.md
#   bash run.sh report   chỉ dựng lại RESULT.md từ logs/, không gọi Claude
# Mỗi ca chạy trong một thư mục tạm mới (hệ điều hành tự dọn), chỉ có công cụ đọc và Skill.
set -euo pipefail
cd "$(dirname "$0")"
MODEL="${LAB_MODEL:-sonnet}"
SKILL=spring-review
SRC=../S01/.claude/skills/$SKILL
command -v jq >/dev/null || { echo "Thiếu jq. Cài bằng: brew install jq" >&2; exit 1; }

IDS=(tang-1 tang-2 tang-3)
PROMPTS=(
  "Không gọi công cụ nào. Chép nguyên văn description của skill $SKILL mà bạn đang thấy."
  "Review giúp file PriceCalculator.java"
  "Review giúp file OrderService.java"
)

# Giữ lại đúng các sự kiện chứng minh việc nạp, theo thứ tự xảy ra. n là vị trí trong stream gốc.
# Bỏ session id, đường dẫn máy và nội dung không liên quan.
# shellcheck disable=SC2016
FILTER='
  def short: tostring | split($ws) | join("<ws>");
  def text: if type == "string" then . else ([.[]? | .text? // empty] | join("\n")) end;
  to_entries[] | .key as $n | .value
  | if .type == "system" and .subtype == "init" then
      {n: $n, event: "init", model, skill_listed: ((.skills // []) | index($skill) != null)}
    elif .type == "assistant" then
      .message.content[]? | select(.type == "tool_use")
      | {n: $n, event: "tool_use", name, input: (.input | short)}
    elif .type == "user" then
      (.message.content | if type == "string" then [{type: "text", text: .}] else . end)[]
      | (if .type == "tool_result" then (.content | text) else (.text // "") end) as $t
      | {n: $n, event: "context", kind: .type, chars: ($t | length),
         has_body: ($t | contains($body)), has_reference: ($t | contains($ref))}
    elif .type == "result" then
      {n: $n, event: "result", subtype, is_error, num_turns,
       has_description: ((.result // "") | contains($desc)), reply: ((.result // "") | short)}
    else empty end'

run_case() {   # $1 = vị trí ca
  local i="$1" ws raw
  ws=$(cd "$(mktemp -d)" && pwd -P)
  cp workspace/*.java "$ws"
  mkdir -p "$ws/.claude/skills" logs
  cp -R "$SRC" "$ws/.claude/skills/"
  echo "[${IDS[$i]}] ${PROMPTS[$i]}" >&2
  raw=$(cd "$ws" && claude -p "${PROMPTS[$i]}" --model "$MODEL" --output-format stream-json --verbose \
    --max-turns 12 --setting-sources project --strict-mcp-config --no-session-persistence \
    --permission-mode dontAsk --tools "Read,Grep,Glob,Skill" \
    --allowedTools "Skill" "Read" "Grep" "Glob" < /dev/null) || true
  if ! printf '%s\n' "$raw" | jq -es '[.[] | select(.type == "result")][0] | . != null and .is_error == false' >/dev/null; then
    echo "claude -p lỗi: $(printf '%s\n' "$raw" | tail -n 1 | cut -c1-300)" >&2
    exit 1
  fi
  # desc: description trong frontmatter. body, ref: dòng tiêu đề chỉ có trong thân SKILL.md, trong file references.
  printf '%s\n' "$raw" | jq -sc --arg ws "$ws" --arg skill "$SKILL" \
    --arg desc "$(sed -n 's/^description: *//p' "$SRC/SKILL.md")" \
    --arg body "# Review code Spring Boot" --arg ref "# Checklist JPA và transaction" \
    "$FILTER" > "logs/${IDS[$i]}.jsonl"
}

report() {
  local lines bytes ref_lines size=HỎNG i
  lines=$(wc -l < "$SRC/SKILL.md" | tr -d ' ')
  bytes=$(wc -c < "$SRC/SKILL.md" | tr -d ' ')
  ref_lines=$(wc -l < "$SRC/references/jpa-checklist.md" | tr -d ' ')
  [ "$lines" -ge 500 ] || size=ĐẠT
  {
    echo "# S02 · Trace nạp 3 tầng của skill $SKILL"
    echo
    echo "Sinh bằng \`run.sh\` từ \`logs/\`. n là vị trí sự kiện trong stream gốc của \`claude -p\`."
    echo
    echo "## 1. Tầng nào được nạp"
    echo
    echo "| Ca | Câu lệnh | Tầng 1: metadata | Tầng 2: thân SKILL.md | Tầng 3: references | Mong đợi | Kết quả |"
    echo "| --- | --- | --- | --- | --- | --- | --- |"
    for i in 0 1 2; do
      jq -rs --arg id "${IDS[$i]}" --arg p "${PROMPTS[$i]}" --argjson want "$((i + 1))" '
        def cell: if . == null then "không nạp" else "có, n=\(.)" end;
        ([.[] | select(.event == "init" and .skill_listed)][0].n) as $t1
        | ([.[] | select(.event == "context" and .has_body)][0].n) as $t2
        | ([.[] | select(.event == "context" and .has_reference)][0].n) as $t3
        | ([.[] | select(.event == "result")][0].has_description) as $quoted
        | ([.[] | select(.event == "tool_use")] | length) as $calls
        | (if $want == 1 then $t1 != null and $t2 == null and $t3 == null and $quoted and $calls == 0
           elif $want == 2 then $t1 != null and $t2 != null and $t3 == null and $t1 < $t2
           else $t1 != null and $t2 != null and $t3 != null and $t1 < $t2 and $t2 < $t3 end) as $ok
        | "| \($id) | \($p) | \($t1 | cell) | \($t2 | cell) | \($t3 | cell) | chỉ tới tầng \($want) | \(if $ok then "ĐẠT" else "HỎNG" end) |"
      ' "logs/${IDS[$i]}.jsonl"
    done
    echo
    echo "Ca tang-1 chỉ ĐẠT khi không gọi công cụ nào mà câu trả lời vẫn chứa nguyên văn description."
    echo
    echo "## 2. Trace đầy đủ"
    for i in 0 1 2; do
      echo
      echo "### ${IDS[$i]}"
      echo
      echo "| n | Sự kiện | Chi tiết |"
      echo "| --- | --- | --- |"
      jq -r '"| \(.n) | \(.event) | " + (
        if .event == "init" then "model \(.model), skill có trong danh sách: \(.skill_listed)"
        elif .event == "tool_use" then "\(.name) `\(.input)`"
        elif .event == "context" then "\(.kind), \(.chars) ký tự"
          + (if .has_body then ", **thân SKILL.md**" else "" end)
          + (if .has_reference then ", **references/jpa-checklist.md**" else "" end)
        else "\(.subtype), \(.num_turns) lượt" end) + " |"' "logs/${IDS[$i]}.jsonl"
    done
    echo
    echo "## 3. Kích thước SKILL.md"
    echo
    echo "| File | Số dòng | Mức khuyến nghị | Kết quả |"
    echo "| --- | --- | --- | --- |"
    echo "| S01/.claude/skills/$SKILL/SKILL.md | $lines ($bytes byte) | dưới 500 dòng | $size |"
    echo "| references/jpa-checklist.md | $ref_lines | chỉ nạp khi cần | không tính vào SKILL.md |"
  } > RESULT.md
  cat RESULT.md
  ! grep -q HỎNG RESULT.md
}

case "${1:-all}" in
  all) for i in 0 1 2; do run_case "$i"; done ;;
  report) ;;
  *) echo "Cách dùng: bash run.sh [report]" >&2; exit 1 ;;
esac
report

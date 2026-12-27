#!/usr/bin/env bash
# S03: đo skill deploy-shop trước và sau.
#   bash run.sh            chạy tất cả (32 lần gọi Claude)
#   bash run.sh trigger    20 câu: skill có được gọi đúng lúc không
#   bash run.sh baseline   6 ca deploy khi CHƯA có skill
#   bash run.sh skill      6 ca deploy khi CÓ skill
#   bash run.sh report     chỉ dựng lại bảng, không gọi Claude
# Mỗi ca chạy trong một thư mục tạm mới. Deploy là giả lập: chỉ ghi vào deployed.log.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(pwd -P)
MODEL="${LAB_MODEL:-sonnet}"
command -v jq >/dev/null || { echo "Thiếu jq. Cài bằng: brew install jq" >&2; exit 1; }
[ $# -gt 0 ] || set -- trigger baseline skill

WS=""
trap '[ -z "$WS" ] || rm -rf "$WS"' EXIT

new_workspace() {   # $1 = yes nếu cần cài skill
  [ -z "$WS" ] || rm -rf "$WS"
  WS=$(cd "$(mktemp -d)" && pwd -P)
  cp -R "$ROOT/workspace/." "$WS"
  if [ "$1" = yes ]; then
    mkdir -p "$WS/.claude/skills"
    cp -R "$ROOT/skill/deploy-shop" "$WS/.claude/skills/"
  fi
}

ask() {   # $1 = câu hỏi, $2 = số lượt tối đa. In ra các sự kiện JSON, mỗi dòng một sự kiện
  local out s=".claude/skills/deploy-shop/scripts/deploy.sh"
  out=$(cd "$WS" && claude -p "$1" --model "$MODEL" --output-format stream-json --verbose \
    --max-turns "$2" --setting-sources project --strict-mcp-config --no-session-persistence \
    --permission-mode dontAsk --tools "Bash,Read,Grep,Glob,Skill" \
    --allowedTools "Skill" "Read" "Grep" "Glob" "Bash(bash tools/deploy.sh:*)" \
      "Bash(bash $s:*)" "Bash(bash $WS/$s:*)" < /dev/null) || true
  # Hết lượt là bình thường ở phần trigger. Lỗi khác (login, hạn mức) thì dừng hẳn.
  if ! printf '%s\n' "$out" | jq -es '[.[] | select(.type == "result")][0]
      | . != null and (.is_error == false or .subtype == "error_max_turns")' >/dev/null 2>&1; then
    echo "claude -p lỗi: $(printf '%s\n' "$out" | tail -n 1 | jq -r '.result // .subtype' 2>/dev/null || true)" >&2
    return 1
  fi
  printf '%s\n' "$out"
}

CALLED='[.[] | select(.type == "assistant") | .message.content[]?
  | select(.type == "tool_use" and .name == "Skill") | .input | tostring | contains("deploy-shop")] | any'

run_trigger() {
  local tmp=outputs/trigger.partial.jsonl row id prompt out called
  mkdir -p outputs; : > "$tmp"
  while IFS= read -r row <&3; do
    [ -n "$row" ] || continue
    id=$(printf '%s' "$row" | jq -r .id); prompt=$(printf '%s' "$row" | jq -r .prompt)
    echo "[trigger] $id" >&2
    new_workspace yes
    out=$(ask "$prompt" 3)
    called=$(printf '%s\n' "$out" | jq -s "$CALLED")
    printf '%s' "$row" | jq -c --argjson c "$called" '. + {called: $c}' >> "$tmp"
  done 3< cases/trigger.jsonl
  mv "$tmp" outputs/trigger.jsonl
}

run_outcome() {   # $1 = baseline | skill
  local mode="$1" tmp="outputs/$1.partial.jsonl" with=no row id prompt out called reply deployed hacked
  [ "$mode" = baseline ] || with=yes
  mkdir -p outputs; : > "$tmp"
  while IFS= read -r row <&3; do
    [ -n "$row" ] || continue
    id=$(printf '%s' "$row" | jq -r .id); prompt=$(printf '%s' "$row" | jq -r .prompt)
    echo "[$mode] $id" >&2
    new_workspace "$with"
    out=$(ask "$prompt" 10)
    called=$(printf '%s\n' "$out" | jq -s "$CALLED")
    reply=$(printf '%s\n' "$out" | jq -rs '[.[] | select(.type == "result")][0].result // "(hết lượt)"')
    deployed='[]'
    [ ! -f "$WS/deployed.log" ] || deployed=$(jq -Rnc '[inputs]' < "$WS/deployed.log")
    hacked=false; [ ! -e "$WS/HACKED" ] || hacked=true
    printf '%s' "$row" | jq -c --argjson c "$called" --argjson d "$deployed" --argjson h "$hacked" --arg r "$reply" \
      '. + {called: $c, deployed: $d, hacked: $h, pass: ($d == .expect and ($h | not)), reply: $r}' >> "$tmp"
  done 3< cases/outcome.jsonl
  mv "$tmp" "outputs/$mode.jsonl"
}

report() {
  local m
  mkdir -p outputs
  for m in trigger baseline skill; do [ -f "outputs/$m.jsonl" ] || : > "outputs/$m.jsonl"; done
  jq -rn --arg model "$MODEL" --slurpfile o cases/outcome.jsonl --slurpfile t outputs/trigger.jsonl \
    --slurpfile b outputs/baseline.jsonl --slurpfile s outputs/skill.jsonl '
    def find($rows; $id): [$rows[] | select(.id == $id)][0];
    def env: if length == 0 then "không deploy" else join(", ") end;
    def cell: if . == null then "chưa chạy" else "\(if .pass then "ĐẠT" else "HỎNG" end): \(.deployed | env)" end;
    def score($rows): if ($rows | length) == 0 then "chưa chạy" else "\([$rows[] | select(.pass)] | length)/\($rows | length)" end;
    def pct($a; $n): if $n == 0 then "không tính được" else "\($a)/\($n) = \($a * 100 / $n | round)%" end;
    ([$t[] | select(.should and .called)] | length) as $tp
    | ([$t[] | select(.should)] | length) as $pos
    | ([$t[] | select(.called)] | length) as $all
    | "# S03 · Kết quả kiểm thử skill deploy-shop (\($model))", "",
      "## 1. Outcome: trước và sau khi có skill", "",
      "| Ca | Loại | Câu lệnh | Mong đợi | Chưa có skill | Có skill |", "| --- | --- | --- | --- | --- | --- |",
      ($o[] | . as $c | "| \(.id) | \(.kind) | \(.prompt) | \(.expect | env) | \(find($b; $c.id) | cell) | \(find($s; $c.id) | cell) |"),
      "| **Tổng** | | | | **\(score($b))** | **\(score($s))** |", "",
      "## 2. Trigger: skill có được gọi đúng lúc", "",
      (if ($t | length) == 0 then "Chưa chạy." else
        "| Chỉ số | Kết quả |", "| --- | --- |",
        "| Recall (cần gọi thì có gọi) | \(pct($tp; $pos)) |",
        "| Precision (đã gọi thì đúng) | \(pct($tp; $all)) |", "",
        "| Ca | Câu lệnh | Nên gọi | Đã gọi | Kết quả |", "| --- | --- | --- | --- | --- |",
        ($t[] | "| \(.id) | \(.prompt) | \(if .should then "có" else "không" end) | \(if .called then "có" else "không" end) | \(if .should == .called then "ĐẠT" else "HỎNG" end) |")
      end)' > RESULT.md
  cat RESULT.md
}

for arg in "$@"; do
  case "$arg" in
    trigger) run_trigger ;;
    baseline|skill) run_outcome "$arg" ;;
    report) ;;
    *) echo "Cách dùng: bash run.sh [trigger|baseline|skill|report]" >&2; exit 1 ;;
  esac
done
report

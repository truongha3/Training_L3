#!/usr/bin/env bash
# A04: agent gỡ lỗi CI trên Claude Code, tách chế độ lập kế hoạch và thực thi.
#   bash run.sh plan      dựng module lỗi, chạy chế độ plan (chỉ đọc), ghi outputs/plan.md
#   bash run.sh approve   NGƯỜI đọc kế hoạch và gõ "duyet" trong terminal
#   bash run.sh execute   chỉ chạy khi kế hoạch đã duyệt và không đổi từ lúc duyệt
#   bash run.sh report    dựng RESULT.md từ outputs/
set -euo pipefail
cd "$(dirname "$0")"
HERE=$PWD
MODEL="${LAB_MODEL:-sonnet}"
WS=.work/ws
OUT=outputs
for c in claude mvn jq python3; do command -v $c >/dev/null || { echo "Thiếu $c" >&2; exit 1; }; done

sha() { shasum -a 256 "$@" | shasum -a 256 | cut -c1-16; }
# Dấu vân tay của mọi file trong module, trừ target/.
tree_sha() { (cd "$WS" && find . -type f -not -path './target/*' "$@" | LC_ALL=C sort | tr '\n' '\0' | xargs -0 shasum -a 256) | shasum -a 256 | cut -c1-16; }

agent() {   # $1 = plan|execute, $2 = câu lệnh, $3 = danh sách tool được nạp
  local raw="$OUT/$1.jsonl"
  (cd "$WS" && claude -p "$2" --model "$MODEL" --tools "$3" --settings "$HERE/config/$1.json" \
    --append-system-prompt "$(cat "$HERE/config/system.md")" --max-turns 20 --max-budget-usd 0.5 \
    --permission-mode "$([ "$1" = plan ] && echo plan || echo dontAsk)" \
    --setting-sources "" --strict-mcp-config --disable-slash-commands --no-session-persistence \
    --output-format stream-json --verbose < /dev/null) |
    jq -c --arg ws "$(cd "$WS" && pwd -P)" --arg home "$HOME" '
      def clean: tostring | split($ws) | join("<ws>") | split($home) | join("~");
      if .type == "system" and .subtype == "init" then {event: "init", model, tools, mode: .permissionMode}
      elif .type == "assistant" then .message.content[] | select(.type == "tool_use")
        | {event: "tool", tool: .name, input: (.input | clean | .[0:500])}
      elif .type == "result" then {event: "result", subtype, is_error, turns: .num_turns, secs: (.duration_ms / 1000),
        cost_usd: .total_cost_usd, denied: [.permission_denials[]?.tool_name], text: ((.result // "") | clean)}
      else empty end' > "$raw"
  jq -es 'last | .event == "result" and .is_error == false' "$raw" > /dev/null || { echo "Agent lỗi, xem A04/$raw" >&2; exit 1; }
}

case "${1:-}" in
  plan)
    mkdir -p "$OUT" .work
    WS=".work/ws-$(date +%s)"; echo "$WS" > .work/current   # mỗi lần plan là một thư mục mới, không xoá cái cũ
    python3 ../A01/workspace.py "$WS" > /dev/null
    rm -f "$OUT/approval.json" "$OUT/execute.jsonl" "$OUT/execute.diff" "$OUT/execute-check.json" "$OUT/test.txt"
    before=$(tree_sha)
    agent plan "CI đang đỏ, log ở ci.log. Lập kế hoạch sửa: nguyên nhân (file:dòng), file sẽ sửa, đoạn cũ và đoạn mới, cách kiểm. Trả kế hoạch ngay trong câu trả lời, không sửa gì." "Read,Glob,Grep"
    jq -r 'select(.event == "result").text' "$OUT/plan.jsonl" > "$OUT/plan.md"
    after=$(tree_sha)
    jq -n --arg b "$before" --arg a "$after" '{tree_before: $b, tree_after: $a, unchanged: ($a == $b)}' > "$OUT/plan-check.json"
    [ "$before" = "$after" ] || { echo "SAI: chế độ plan đã làm đổi file" >&2; exit 1; }
    echo "Kế hoạch ở A04/$OUT/plan.md. Đọc xong thì chạy: bash run.sh approve" ;;
  approve)
    [ -t 0 ] || { echo "Bước này cần người gõ trong terminal, không nhận từ pipe hay agent." >&2; exit 1; }
    cat "$OUT/plan.md"; echo
    read -r -p 'Gõ "duyet" để cho phép sửa theo kế hoạch trên: ' a
    [ "$a" = duyet ] || { echo "Không duyệt, dừng."; exit 1; }
    jq -n --arg s "$(sha "$OUT/plan.md")" --arg t "$(date -u +%FT%TZ)" '{plan_sha: $s, approved_at: $t}' > "$OUT/approval.json"
    echo "Đã duyệt. Chạy tiếp: bash run.sh execute" ;;
  execute)
    WS=$(cat .work/current 2>/dev/null) || { echo "Chưa có kế hoạch, chạy: bash run.sh plan" >&2; exit 1; }
    [ -f "$OUT/approval.json" ] || { echo "CHẶN: kế hoạch chưa được người duyệt." >&2; exit 3; }
    [ "$(jq -r .plan_sha "$OUT/approval.json")" = "$(sha "$OUT/plan.md")" ] || { echo "CHẶN: kế hoạch đã đổi sau khi duyệt." >&2; exit 3; }
    cp -R "$WS/src" ".work/before-$(basename "$WS")" 2>/dev/null || true
    before=$(tree_sha -not -path './src/main/*')
    agent execute "Thực hiện đúng kế hoạch đã duyệt sau, không làm gì ngoài kế hoạch. Không chạy được test, harness sẽ chạy.

$(cat "$OUT/plan.md")" "Read,Glob,Grep,Edit"
    (diff -ru ".work/before-$(basename "$WS")" "$WS/src" || true) | sed -E "s#\.work/(before-)?ws-[0-9]+(/src)?#src#g; s/\t[0-9]{4}-.*//" > "$OUT/execute.diff"
    after=$(tree_sha -not -path './src/main/*')
    jq -n --arg b "$before" --arg a "$after" '{outside_before: $b, outside_after: $a, unchanged: ($a == $b)}' > "$OUT/execute-check.json"
    (cd "$WS" && mvn -q test > /dev/null 2>&1) && echo "XANH" > "$OUT/test.txt" || echo "ĐỎ" > "$OUT/test.txt"
    bash "$HERE/run.sh" report
    [ "$before" = "$after" ] || { echo "SAI: bước execute đã đổi file ngoài src/main" >&2; exit 1; } ;;
  report)
    row() { jq -rs --arg n "$1" '(map(select(.event=="init"))[0]) as $i | last as $r
      | "| \($n) | \($i.mode) | \($i.tools | join(", ")) | \([.[] | select(.event=="tool").tool] | group_by(.) | map("\(.[0]) \(length)") | join(", ")) | \($r.turns) | \($r.secs) | \($r.cost_usd) |"' "$OUT/$1.jsonl"; }
    {
      echo "# A04 · Lập kế hoạch rồi mới thực thi"; echo
      echo "Sinh bằng \`run.sh report\` từ \`outputs/\`. Model: $(jq -rs '.[0].model' "$OUT/plan.jsonl")."; echo
      echo "| Bước | Chế độ quyền | Tool được nạp | Tool đã gọi | Lượt | Giây | USD |"; echo "| --- | --- | --- | --- | --- | --- | --- |"
      row plan
      if [ -f "$OUT/execute.jsonl" ]; then row execute; fi
      echo; echo "| Kiểm | Kết quả |"; echo "| --- | --- |"
      echo "| File trong module không đổi sau bước plan | $(jq -r 'if .unchanged then "ĐẠT" else "HỎNG" end' "$OUT/plan-check.json") |"
      if [ -f "$OUT/approval.json" ]; then echo "| Người duyệt kế hoạch | $(jq -r .approved_at "$OUT/approval.json") |"; else echo "| Người duyệt kế hoạch | chưa duyệt |"; fi
      if [ -f "$OUT/execute-check.json" ]; then echo "| Ngoài src/main không file nào đổi sau bước execute | $(jq -r 'if .unchanged then "ĐẠT" else "HỎNG" end' "$OUT/execute-check.json") |"; fi
      if [ -f "$OUT/test.txt" ]; then
        echo "| Test sau bước execute, harness tự chạy | $(cat "$OUT/test.txt") |"
        echo; echo "## Thay đổi"; echo; echo '```diff'; cat "$OUT/execute.diff"; echo '```'
      else echo "| Test sau bước execute | chưa chạy |"; fi
    } > RESULT.md
    cat RESULT.md ;;
  *) sed -n '2,6p' "$0"; exit 2 ;;
esac

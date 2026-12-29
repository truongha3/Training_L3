#!/usr/bin/env bash
# Kiểm MCP server theo 2 đường: gửi JSON-RPC thẳng qua stdio, và gọi qua Claude Code.
#   bash run.sh            chạy hết, ghi 3 log và RESULT.md
#   MODEL=opus bash run.sh đổi model
set -euo pipefail
cd "$(dirname "$0")"
MODEL="${MODEL:-sonnet}"
JAR=target/specpilot-mcp.jar
TOOLS=mcp__specpilot__db_search_tables,mcp__specpilot__db_describe_table
LOGS=(01-giao-thuc 02-model-goi-tool 03-nguoi-dung-goi-prompt)

for cmd in java claude jq; do
  command -v "$cmd" >/dev/null || { echo "Thiếu lệnh: $cmd"; exit 1; }
done
[ -f "$JAR" ] || { echo "Chưa có $JAR. Chạy: sh mvnw -q package"; exit 1; }
mkdir -p logs

# Không qua model: script đóng vai client, gửi từng request và chờ trả lời.
protocol() { # $1 = tên log
  local raw="logs/$1.raw.jsonl" out="logs/$1.log" i id=0 req
  local requests=(
    '{"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"run.sh","version":"1"}}}'
    '{"method":"tools/list"}'
    '{"method":"resources/list"}'
    '{"method":"prompts/list"}'
    '{"method":"tools/call","params":{"name":"db_search_tables","arguments":{"keyword":"customer"}}}'
    '{"method":"resources/read","params":{"uri":"db://schema"}}'
    '{"method":"prompts/get","params":{"name":"tao_dto","arguments":{"table":"orders"}}}'
    '{"method":"tools/call","params":{"name":"db_describe_table","arguments":{"table":"order"}}}'
  )
  : > "$raw"
  {
    for req in "${requests[@]}"; do
      id=$((id + 1))
      jq -nc --argjson id "$id" --argjson req "$req" '{jsonrpc: "2.0", id: $id} + $req'
      for ((i = 0; i < 300; i++)); do # tối đa 30 giây
        grep -q "\"id\":$id," "$raw" && break
        sleep 0.1
      done
      grep -q "\"id\":$id," "$raw" || { echo "Server không trả lời request $id" >&2; exit 1; }
      if [ "$id" = 1 ]; then echo '{"jsonrpc":"2.0","method":"notifications/initialized"}'; fi
    done
  } | java -Dfile.encoding=UTF-8 -jar "$JAR" >> "$raw"
  id=0
  for req in "${requests[@]}"; do
    id=$((id + 1))
    echo "REQUEST   $(jq -r '.method' <<< "$req") $(jq -c '.params // {} | del(.clientInfo, .capabilities)' <<< "$req")"
    jq -r --argjson id "$id" 'select(.id == $id) | .result |
      if .serverInfo then "\(.serverInfo.name) \(.serverInfo.version), capabilities: \(.capabilities | keys | join(", "))"
      elif .tools then .tools[] | "- \(.name): \(.description)"
      elif .resources then .resources[] | "- \(.uri): \(.description)"
      elif .prompts then .prompts[] | "- \(.name)(\([.arguments[].name] | join(", "))): \(.description)"
      elif .contents then .contents[].text
      elif .messages then .messages[] | "role=\(.role)\n\(.content.text)"
      else "is_error=\(.isError)\n\(.content[0].text)" end' "$raw"
    echo
  done > "$out"
}

ask() { # $1 = tên log, $2 = câu người dùng gõ
  local raw="logs/$1.raw.jsonl" out="logs/$1.log"
  # --tools "" tắt tool có sẵn, để model chỉ còn tool của server này.
  claude -p "$2" --model "$MODEL" --tools "" \
    --mcp-config mcp.json --strict-mcp-config --allowedTools "$TOOLS" \
    --output-format stream-json --verbose < /dev/null > "$raw" || { echo "claude báo lỗi, xem $raw"; exit 1; }
  {
    echo "NGƯỜI DÙNG   $2"
    jq -r '
      def text: if type == "array" then map(.text // "") | join("") else tostring end;
      if .type == "system" and .subtype == "init" then
        "MCP SERVER   " + ([.mcp_servers[]? | "\(.name)=\(.status)"] | join(", "))
      elif .type == "assistant" then .message.content[]? |
        if .type == "tool_use" then "TOOL_USE     \(.name) \(.input | tojson)"
        elif .type == "text" then "MODEL        \(.text)" else empty end
      elif .type == "user" then .message.content[]? | objects | select(.type == "tool_result") |
        "TOOL_RESULT  is_error=\(.is_error // false)\n\(.content | text)"
      else empty end' "$raw"
  } > "$out"
}

# Ba phần độc lập nên chạy song song. Xoá log cũ để không lấy nhầm kết quả lần trước.
for name in "${LOGS[@]}"; do rm -f "logs/$name.log" "logs/$name.raw.jsonl"; done
rm -f RESULT.md
protocol "${LOGS[0]}" & p1=$!
ask "${LOGS[1]}" "Thông tin khách hàng nằm ở bảng nào, bảng đó có những cột gì? Trả lời ngắn gọn." & p2=$!
ask "${LOGS[2]}" "/mcp__specpilot__tao_dto orders" & p3=$!
ok=1
for p in "$p1" "$p2" "$p3"; do wait "$p" || ok=0; done
[ "$ok" = 1 ] || exit 1

fail=0
rows=""
check() { # $1 = tên log, $2 = điều cần chứng minh, $3 = điều kiện jq trên raw log (đọc thành mảng)
  local status=SAI
  if jq -se "$3" "logs/$1.raw.jsonl" > /dev/null; then status=OK; else fail=1; fi
  echo "$status  $2"
  rows+="| $2 | $status | logs/$1.log |"$'\n'
}
r() { echo "([.[] | select(.id == $1) | .result][0])"; }
CALLS='[.[] | select(.type == "assistant") | .message.content[]? | select(.type == "tool_use")]'
GOOD='[.[] | select(.type == "user") | .message.content[]? | objects | select(.type == "tool_result") | .is_error // false] | any(. == false)'
echo "=== Kiểm tra"
check "${LOGS[0]}" "stdout chỉ có message JSON-RPC" 'length > 0 and all(.[]; .jsonrpc == "2.0")'
check "${LOGS[0]}" "Server công bố 2 tool, 1 resource, 1 prompt" "($(r 2).tools | length) == 2 and ($(r 3).resources | length) == 1 and ($(r 4).prompts | length) == 1"
check "${LOGS[0]}" "Tool db_search_tables tìm ra bảng" "$(r 5) | .isError == false and (.content[0].text | contains(\"customers\"))"
check "${LOGS[0]}" "Resource db://schema trả về đủ 3 bảng" "$(r 6).contents[0].text | contains(\"Bảng customers:\") and contains(\"Bảng orders:\") and contains(\"Bảng order_items:\")"
check "${LOGS[0]}" "Prompt tao_dto trả về message role user" "$(r 7).messages[0] | .role == \"user\" and (.content.text | contains(\"orders\"))"
check "${LOGS[0]}" "Sai tên bảng: is_error kèm cách sửa, server không dừng" "$(r 8) | .isError == true and (.content[0].text | contains(\"db_search_tables\"))"
check "${LOGS[1]}" "Claude Code nối được server, model tự gọi tool thành công" "($CALLS | length) > 0 and ($GOOD)"
check "${LOGS[2]}" "Người dùng gọi prompt, model làm theo và gọi db_describe_table(orders)" "($CALLS | any(.name == \"mcp__specpilot__db_describe_table\" and .input.table == \"orders\")) and ($GOOD)"

# RESULT.md sinh từ log, không sửa tay.
{
  echo "# Kết quả T02"
  echo
  echo "Sinh bởi run.sh lúc $(date '+%Y-%m-%d %H:%M'). Model: $(jq -r 'select(.type == "system" and .subtype == "init") | .model' "logs/${LOGS[1]}.raw.jsonl" | head -1)."
  echo
  echo "| Điều cần chứng minh | Kết quả | Log |"
  echo "|---|---|---|"
  printf '%s' "$rows"
  for name in "${LOGS[@]}"; do
    printf '\n## %s\n\n~~~\n' "$name"
    cat "logs/$name.log"
    echo '~~~'
  done
} > RESULT.md
echo "Đã ghi RESULT.md"
exit "$fail"

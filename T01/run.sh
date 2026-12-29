#!/usr/bin/env bash
# Chạy 2 câu hỏi qua Claude Code, gửi thêm input sai schema thẳng tới server, rồi lưu log.
#   bash run.sh            chạy hết, ghi 3 log
#   MODEL=opus bash run.sh đổi model
set -euo pipefail
cd "$(dirname "$0")"
MODEL="${MODEL:-sonnet}"
JAR=target/specpilot-mcp.jar
TOOL=mcp__specpilot__db_describe_table

for cmd in java claude jq; do
  command -v "$cmd" >/dev/null || { echo "Thiếu lệnh: $cmd"; exit 1; }
done
[ -f "$JAR" ] || { echo "Chưa có $JAR. Chạy: sh mvnw -q package"; exit 1; }
mkdir -p logs

ask() { # $1 = tên log, $2 = câu hỏi
  local raw="logs/$1.raw.jsonl" out="logs/$1.log"
  # --tools "" tắt tool có sẵn, để model chỉ còn tool của mình.
  claude -p "$2" --model "$MODEL" --tools "" \
    --mcp-config mcp.json --strict-mcp-config --allowedTools "$TOOL" \
    --output-format stream-json --verbose < /dev/null > "$raw" || { echo "claude báo lỗi, xem $raw"; exit 1; }
  # Raw log bỏ trường is_error khi gọi thành công, nên script điền false cho trường hợp đó.
  {
    echo "CÂU HỎI      $2"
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

# Model thường gửi đúng kiểu, nên input sai schema phải gửi thẳng tới server (không qua model).
check_schema() { # $1 = tên log
  local raw="logs/$1.raw.jsonl" out="logs/$1.log" id=1 args
  local inputs=('{}' '{"table":123}' '{"table":"orders; DROP TABLE orders"}')
  wait_id() { # chờ server trả lời request số $1, tối đa 30 giây
    local i
    for ((i = 0; i < 150; i++)); do
      grep -q "\"id\":$1," "$raw" && return 0
      sleep 0.2
    done
    echo "Server không trả lời request $1" >&2
    return 1
  }
  : > "$raw"
  {
    echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"run.sh","version":"1"}}}'
    wait_id 1
    echo '{"jsonrpc":"2.0","method":"notifications/initialized"}'
    for args in "${inputs[@]}"; do
      id=$((id + 1))
      jq -nc --argjson id "$id" --argjson args "$args" \
        '{jsonrpc: "2.0", id: $id, method: "tools/call", params: {name: "db_describe_table", arguments: $args}}'
      wait_id "$id"
    done
  } | java -Dfile.encoding=UTF-8 -jar "$JAR" >> "$raw"
  id=1
  for args in "${inputs[@]}"; do
    id=$((id + 1))
    echo "INPUT        $args"
    jq -r --argjson id "$id" 'select(.id == $id) |
      "TOOL_RESULT  is_error=\(.result.isError)\n\(.result.content[0].text)\n"' "$raw"
  done > "$out"
}

# Hai câu độc lập nên chạy song song. Xoá log cũ để không lấy nhầm kết quả lần trước.
rm -f logs/01-goi-dung.* logs/02-tra-loi.* logs/03-sai-schema.* RESULT.md
ask 01-goi-dung "Bảng orders có những cột nào? Trả lời ngắn gọn." & p1=$!
ask 02-tra-loi  "Xem cấu trúc bảng tên là order rồi liệt kê các cột bắt buộc nhập. Trả lời ngắn gọn." & p2=$!
ok=1
wait "$p1" || ok=0
wait "$p2" || ok=0
[ "$ok" = 1 ] || exit 1
check_schema 03-sai-schema
for name in 01-goi-dung 02-tra-loi 03-sai-schema; do
  echo
  echo "=== $name"
  cat "logs/$name.log"
done

echo
echo "=== Kiểm tra"
fail=0
rows=""
check() { # $1 = tên log, $2 = điều cần chứng minh, $3 = điều kiện jq trên raw log (đọc thành mảng)
  local status=SAI
  if jq -se "$3" "logs/$1.raw.jsonl" > /dev/null; then status=OK; else fail=1; fi
  echo "$status  $2"
  rows+="| $2 | $status | logs/$1.log |"$'\n'
}
# Danh sách true/false theo thứ tự các lần gọi: true là lần gọi bị lỗi.
ERRORS='[.[] | select(.type == "user") | .message.content[]? | objects | select(.type == "tool_result") | .is_error // false]'
# Kết quả của request số $id khi gửi thẳng tới server.
by_id() { echo "([.[] | select(.id == $1) | .result][0] | .isError == true and (.content[0].text | $2))"; }
SDK='contains("input validation failed")'
check 01-goi-dung "Có một lần gọi đúng" "$ERRORS | any(. == false)"
check 02-tra-loi "Có một lần trả lỗi" "$ERRORS | any(. == true)"
check 02-tra-loi "Sau lỗi, model tự gọi lại thành công" "$ERRORS | index(true) as \$i | \$i != null and (.[\$i:] | any(. == false))"
check 03-sai-schema "Thiếu tham số table: schema chặn trước khi tool chạy" "$(by_id 2 "$SDK")"
check 03-sai-schema "Tham số table sai kiểu: schema chặn trước khi tool chạy" "$(by_id 3 "$SDK")"
check 03-sai-schema "Đúng kiểu nhưng chứa câu SQL: code trong tool từ chối" "$(by_id 4 'contains("không gửi câu SQL")')"

# RESULT.md sinh từ log, không sửa tay.
{
  echo "# Kết quả T01"
  echo
  echo "Sinh bởi run.sh lúc $(date '+%Y-%m-%d %H:%M'). Model: $(jq -r 'select(.type == "system" and .subtype == "init") | .model' logs/01-goi-dung.raw.jsonl | head -1)."
  echo
  echo "| Điều cần chứng minh | Kết quả | Log |"
  echo "|---|---|---|"
  printf '%s' "$rows"
  for name in 01-goi-dung 02-tra-loi 03-sai-schema; do
    echo
    echo "## $name"
    echo
    echo '```'
    cat "logs/$name.log"
    echo '```'
  done
} > RESULT.md
echo "Đã ghi RESULT.md"
exit "$fail"

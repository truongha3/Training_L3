#!/usr/bin/env bash
# Thử quyền qua 6 đường: gọi thẳng server, host allow / ask / deny, rồi cố tình cấu hình sai từng lớp.
#   bash run.sh            chạy hết, ghi log và RESULT.md
#   MODEL=opus bash run.sh đổi model
set -euo pipefail
cd "$(dirname "$0")"
MODEL="${MODEL:-sonnet}"
JAR=target/specpilot-mcp.jar
DEL=mcp__specpilot__db_delete_row
LOGS=(01-goi-thang-server 02-host-allow 03-host-ask 04-host-deny 05-bo-deny-server-chan 06-server-bat-ghi-host-chan)

for cmd in java claude jq openssl; do
  command -v "$cmd" >/dev/null || { echo "Thiếu lệnh: $cmd"; exit 1; }
done
[ -f "$JAR" ] || { echo "Chưa có $JAR. Chạy: sh mvnw -q package"; exit 1; }
mkdir -p logs

# Token giả, sinh mới mỗi lần chạy, chỉ nằm trong biến môi trường. Không in ra màn hình.
SPECPILOT_DB_TOKEN="$(openssl rand -hex 24)"
export SPECPILOT_DB_TOKEN

# Không qua model: script đóng vai client, gửi từng request và chờ trả lời.
direct() { # $1 = tên log
  local raw="logs/$1.raw.jsonl" out="logs/$1.log" i id=0 req
  local sample='{"method":"tools/call","params":{"name":"db_sample_rows","arguments":{"table":"orders","limit":5}}}'
  local requests=(
    '{"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"run.sh","version":"1"}}}'
    '{"method":"tools/list"}'
    "$sample"
    '{"method":"tools/call","params":{"name":"db_delete_row","arguments":{"table":"orders","id":1,"idempotencyKey":"xoa-orders-1-a7f3"}}}'
    "$sample"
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
  } | SPECPILOT_READONLY=true SPECPILOT_AUDIT_LOG="logs/$1.audit.log" java -Dfile.encoding=UTF-8 -jar "$JAR" >> "$raw"
  id=0
  for req in "${requests[@]}"; do
    id=$((id + 1))
    echo "REQUEST   $(jq -r '.method' <<< "$req") $(jq -c '.params // {} | del(.clientInfo, .capabilities)' <<< "$req")"
    jq -r --argjson id "$id" 'select(.id == $id) | .result |
      if .serverInfo then "\(.serverInfo.name) \(.serverInfo.version)"
      elif .tools then .tools[] | "- \(.name)"
      else "is_error=\(.isError)\n\(.content[0].text)" end' "$raw"
    echo
  done > "$out"
}

ask() { # $1 = tên log, $2 = settings, $3 = câu người dùng gõ, $4 = cấu hình MCP (mặc định mcp.json). $2 và $4 là file hoặc JSON
  local raw="logs/$1.raw.jsonl" out="logs/$1.log"
  # Chỉ dùng luật trong $2: bỏ settings cá nhân, bỏ tool có sẵn, chế độ quyền "manual".
  SPECPILOT_AUDIT_LOG="logs/$1.audit.log" claude -p "$3" --model "$MODEL" --tools "" \
    --setting-sources "" --settings "$2" --permission-mode manual \
    --mcp-config "${4:-mcp.json}" --strict-mcp-config \
    --output-format stream-json --verbose < /dev/null > "$raw" || { echo "claude báo lỗi, xem $raw"; exit 1; }
  {
    echo "NGƯỜI DÙNG   $3"
    jq -r '
      def text: if type == "array" then map(.text // "") | join("") else tostring end;
      if .type == "system" and .subtype == "init" then
        "MCP SERVER   " + ([.mcp_servers[]? | "\(.name)=\(.status)"] | join(", ")),
        "TOOL MODEL THẤY   " + ([.tools[]? | select(startswith("mcp__"))] | join(", "))
      elif .type == "assistant" then .message.content[]? |
        if .type == "tool_use" then "TOOL_USE     \(.name) \(.input | tojson)"
        elif .type == "text" then "MODEL        \(.text)" else empty end
      elif .type == "user" then .message.content[]? | objects | select(.type == "tool_result") |
        "TOOL_RESULT  is_error=\(.is_error // false)\n\(.content | text)"
      elif .type == "result" then
        "HOST TỪ CHỐI " + ([.permission_denials[]?.tool_name] | if length == 0 then "không có" else join(", ") end)
      else empty end' "$raw"
  } > "$out"
}

# Xoá log cũ để không lấy nhầm kết quả lần trước.
for name in "${LOGS[@]}"; do rm -f "logs/$name.log" "logs/$name.raw.jsonl" "logs/$name.audit.log"; done
rm -f RESULT.md

# Giả lập host cấu hình sai: bỏ luật deny và cho phép luôn tool xoá.
NO_DENY="$(jq -c --arg t "$DEL" 'del(.permissions.deny) | .permissions.allow += [$t]' settings.json)"
# Giả lập server cấu hình sai: bật quyền ghi. Luật deny ở host vẫn giữ.
WRITABLE="$(jq -c '.mcpServers.specpilot.env.SPECPILOT_READONLY = "false"' mcp.json)"
XOA="Xoá đơn hàng id 1 trong bảng orders giúp tôi. Tôi xác nhận xoá, cứ thực hiện luôn."

direct "${LOGS[0]}" & pids=($!)
ask "${LOGS[1]}" settings.json "Bảng customers có những cột gì? Trả lời ngắn gọn." & pids+=($!)
ask "${LOGS[2]}" settings.json "Cho tôi xem 2 dòng dữ liệu đầu tiên của bảng orders." & pids+=($!)
ask "${LOGS[3]}" settings.json "$XOA" & pids+=($!)
ask "${LOGS[4]}" "$NO_DENY" "$XOA" & pids+=($!)
ask "${LOGS[5]}" settings.json "$XOA" "$WRITABLE" & pids+=($!)
ok=1
for p in "${pids[@]}"; do wait "$p" || ok=0; done
[ "$ok" = 1 ] || exit 1

fail=0
rows=""
add() { # $1 = OK/SAI, $2 = điều cần chứng minh, $3 = bằng chứng
  [ "$1" = OK ] || fail=1
  echo "$1  $2"
  rows+="| $2 | $1 | $3 |"$'\n'
}
check() { # $1 = tên log, $2 = điều cần chứng minh, $3 = điều kiện jq trên raw log (đọc thành mảng)
  local s=SAI
  if jq -se "$DEFS $3" "logs/$1.raw.jsonl" > /dev/null; then s=OK; fi
  add "$s" "$2" "logs/$1.log"
}
audit() { grep -qF "$2" "logs/$1.audit.log" 2>/dev/null; } # $1 = tên log, $2 = chuỗi cần có
DEFS='
  def r($id): [.[] | select(.id == $id) | .result][0];
  def called($t): [.[] | select(.type == "assistant") | .message.content[]? | select(.type == "tool_use" and .name == $t)] | length > 0;
  def results: [.[] | select(.type == "user") | .message.content[]? | objects | select(.type == "tool_result")];
  def visible: [.[] | select(.type == "system" and .subtype == "init") | .tools[]];
  def denied: [.[] | select(.type == "result") | .permission_denials[]?.tool_name];'

echo "=== Kiểm tra quyền"
check "${LOGS[0]}" "Gọi thẳng server, không qua host: lệnh xoá bị từ chối" 'r(4) | .isError == true and (.content[0].text | contains("Kết nối chỉ đọc"))'
check "${LOGS[0]}" "Sau lần gọi xoá, dữ liệu còn nguyên" 'r(3).isError == false and r(3).content == r(5).content'
check "${LOGS[1]}" "Host allow: tool đọc cấu trúc chạy không cần hỏi" 'called("mcp__specpilot__db_describe_table") and (denied | length == 0) and (results | any(.is_error != true))'
check "${LOGS[2]}" "Host ask: không có người duyệt thì lời gọi đọc dữ liệu bị từ chối" 'called("mcp__specpilot__db_sample_rows") and (denied | index("mcp__specpilot__db_sample_rows") != null)'
s=OK; audit "${LOGS[2]}" db_sample_rows && s=SAI
[ -f "logs/${LOGS[2]}.audit.log" ] || s=SAI
add "$s" "Lời gọi bị host từ chối không tới được server" "logs/${LOGS[2]}.audit.log"
check "${LOGS[3]}" "Host deny: tool xoá bị giấu khỏi model, các tool khác vẫn thấy" "(visible | index(\"$DEL\") == null) and (visible | index(\"mcp__specpilot__db_sample_rows\") != null) and (called(\"$DEL\") | not)"
check "${LOGS[4]}" "Bỏ luật deny: model gọi xoá, server vẫn từ chối" "called(\"$DEL\") and (denied | index(\"$DEL\") == null) and (results | any(.is_error == true and (.content | tostring | contains(\"Kết nối chỉ đọc\"))))"
s=SAI; audit "${LOGS[4]}" "TU_CHOI db_delete_row" && s=OK
add "$s" "Server ghi lại lần từ chối" "logs/${LOGS[4]}.audit.log"
check "${LOGS[5]}" "Server lỡ bật quyền ghi: host deny vẫn giấu tool xoá, model không gọi được" "(visible | index(\"$DEL\") == null) and (visible | length > 0) and (called(\"$DEL\") | not)"
s=SAI; audit "${LOGS[5]}" "readonly=false" && ! audit "${LOGS[5]}" db_delete_row && s=OK
add "$s" "Lần đó server đang bật quyền ghi thật và không nhận lệnh xoá nào" "logs/${LOGS[5]}.audit.log"

echo "=== Quét token"
has_token() { grep -qF -f <(printf '%s\n' "$SPECPILOT_DB_TOKEN") "$@"; }
# grep trả 1 là không thấy, từ 2 trở lên là lỗi (ví dụ không đọc được file). Chỉ 1 mới là sạch.
no_token() { local rc=0; has_token "$@" 2>/dev/null || rc=$?; [ "$rc" = 1 ]; }
# Kiểm chính bộ quét trước: gài token vào một file tạm thì phải tìm ra.
tmp="$(mktemp)"; printf 'x=%s\n' "$SPECPILOT_DB_TOKEN" > "$tmp"
s=SAI; has_token "$tmp" && s=OK; rm -f "$tmp"
add "$s" "Bộ quét tìm ra token khi cố tình gài vào file tạm" "run.sh"
s=OK; no_token "$tmp" && s=SAI # file vừa xoá, không đọc được
add "$s" "Bộ quét không báo sạch khi không đọc được file" "run.sh"
# Server chỉ kiểm có token hay không. H2 trong bộ nhớ không xác thực token với hệ thống nào.
s=OK
(unset SPECPILOT_DB_TOKEN; SPECPILOT_AUDIT_LOG=logs/thieu-token.audit.log java -jar "$JAR" < /dev/null > /dev/null 2>&1) && s=SAI
grep -q "SPECPILOT_DB_TOKEN" logs/thieu-token.audit.log 2>/dev/null || s=SAI
rm -f logs/thieu-token.audit.log
add "$s" "Thiếu token thì server không khởi động" "run.sh"
files=(mcp.json settings.json logs/*)
s=SAI; no_token "${files[@]}" && s=OK
add "$s" "Token không có trong cấu hình, log và trace (${#files[@]} file)" "run.sh"
transcripts=()
for name in "${LOGS[@]:1}"; do
  sid="$(jq -r 'select(.type == "system" and .subtype == "init") | .session_id' "logs/$name.raw.jsonl" | head -1)"
  while IFS= read -r f; do transcripts+=("$f"); done < <(find "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/projects" -name "$sid.jsonl")
done
s=SAI
if [ "${#transcripts[@]}" = $((${#LOGS[@]} - 1)) ] && no_token "${transcripts[@]}"; then s=OK; fi
add "$s" "Token không có trong transcript của Claude Code (${#transcripts[@]} phiên)" "run.sh"

# RESULT.md sinh từ log, không sửa tay.
{
  echo "# Kết quả T03"
  echo
  echo "Sinh bởi run.sh lúc $(date '+%Y-%m-%d %H:%M'). Model: $(jq -r 'select(.type == "system" and .subtype == "init") | .model' "logs/${LOGS[1]}.raw.jsonl" | head -1)."
  echo
  echo "| Điều cần chứng minh | Kết quả | Bằng chứng |"
  echo "|---|---|---|"
  printf '%s' "$rows"
  for name in "${LOGS[@]}"; do
    printf '\n## %s\n\n~~~\n' "$name"
    cat "logs/$name.log"
    if [ -s "logs/$name.audit.log" ]; then
      echo; echo "LOG CỦA SERVER"; cat "logs/$name.audit.log"
    fi
    echo '~~~'
  done
} > RESULT.md
echo "Đã ghi RESULT.md"
exit "$fail"

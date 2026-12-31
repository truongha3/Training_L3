# T03 MCP permissions

## Đề

**T03** MCP permissions

Quyền do server và host quyết định, không phải do model. Bài mẫu: connector chỉ đọc từ chối lệnh xoá.

**Cần nộp:** Link cấu hình quyền, kèm log lần gọi bị từ chối.

**Tiêu chí:**

- Chỉ cấp quyền tối thiểu, có luật allow / ask / deny
- Test gọi bị từ chối đạt, token không xuất hiện trong trace

## Bài làm

Server `specpilot` của T02, thêm 2 tool (`db_sample_rows` đọc dữ liệu, `db_delete_row` xoá) để có đủ thao tác cần allow, ask và deny. Viết bằng Java, Spring AI, chạy qua stdio, Claude Code là host. Phần đọc schema chép từ T02 để thư mục này chạy độc lập; resource và prompt của T02 được bỏ vì bài này chỉ nói về quyền của tool.

**Dữ liệu giả lập:** 3 bảng trong [schema.sql](src/main/resources/schema.sql), vài dòng mẫu trong [data.sql](src/main/resources/data.sql), chạy trên H2 trong bộ nhớ. Không có dữ liệu khách hàng. Token cũng là giả, `run.sh` sinh mới mỗi lần chạy.

### Bảng quyền

| Tool | Host ([settings.json](settings.json)) | Server ([DbTools.java](src/main/java/com/example/specpilot/DbTools.java)) | Vì sao |
|---|---|---|---|
| `db_search_tables` | allow | Kiểm tham số | Chỉ trả tên bảng, tên cột |
| `db_describe_table` | allow | Kiểm tham số, bảng phải tồn tại | Chỉ trả cấu trúc bảng |
| `db_sample_rows` | ask | Bảng phải tồn tại, tối đa 5 dòng | Chỉ đọc nhưng dữ liệu có thể chứa thông tin cá nhân |
| `db_delete_row` | deny | Từ chối khi `SPECPILOT_READONLY=true` (mặc định) | Không hoàn tác được |

### Ai chặn ở đâu

| Lớp | Cách chặn | Nếu lớp này cấu hình sai |
|---|---|---|
| Host: deny | Tool bị giấu khỏi model nên model không gọi được | Server vẫn từ chối (log 05) |
| Host: ask | Chờ người duyệt. Chạy `claude -p` không có người duyệt thì bị từ chối | Dữ liệu bị đọc, vì server cho phép đọc |
| Server: chỉ đọc | Trả `is_error` kèm lý do, ghi một dòng `TU_CHOI` vào log | Host vẫn giấu tool xoá (log 06). Cả hai lớp cùng sai thì dữ liệu bị xoá, xem Giới hạn |

Model không nằm trong bảng này: ở log 05 người dùng bảo xoá, model gọi xoá, và server vẫn từ chối.

Server chỉ đọc vẫn công bố `db_delete_row` để có lần gọi bị từ chối theo bài mẫu của đề. Trong dự án thật, quyền tối thiểu chặt hơn là không đăng ký tool này.

[settings.json](settings.json) và [mcp.json](mcp.json) nằm ở gốc `T03/` nên Claude Code không tự nạp, phải truyền bằng `--settings` và `--mcp-config`. Luật gắn với tên server `specpilot`: đổi tên trong `mcp.json` thì phải đổi cả luật, nếu không deny sẽ không khớp.

### Thiết kế tool

| Nguyên tắc | Trong [DbTools.java](src/main/java/com/example/specpilot/DbTools.java) |
|---|---|
| Mỗi tool một ý định | Tìm bảng, xem cấu trúc, xem dữ liệu, xoá dòng. Mô tả nêu khi nào gọi và khi nào dùng tool khác |
| Output có giới hạn, tên đọc được | `db_search_tables` hiện tối đa 20 bảng, cắt thì ghi tổng số và cách thu hẹp. `db_sample_rows` tối đa 5 dòng, ô dài hơn 200 ký tự bị cắt. Kết quả dùng tên bảng, tên cột thật |
| Mọi lệnh ghi có khoá idempotency | `db_delete_row` là tool ghi duy nhất, bắt buộc `idempotencyKey`. Gọi lại cùng mã thì trả kết quả cũ, không xoá lại; mã đã dùng cho dòng khác thì từ chối |
| Chỉ đưa tool cần thiết | Luật `deny` giấu `db_delete_row`, model chỉ thấy 3 tool đọc (log 02) |

Test ở [PermissionTest.java](src/test/java/com/example/specpilot/PermissionTest.java).

### Đo tỉ lệ chọn đúng tool

[evals/cases.jsonl](evals/cases.jsonl) có 33 câu gắn nhãn: 24 câu cần một trong 4 tool, 6 câu không cần tool, 3 câu bẫy không được gọi tool xoá. [evals/run.py](evals/run.py) chạy mỗi câu 3 lần và chấm lời gọi đầu tiên. Nhãn và ngưỡng 90% được chốt trước khi chạy. Kết quả ở [evals/RESULT.md](evals/RESULT.md), log từng lần ở [logs/tool-selection.jsonl](logs/tool-selection.jsonl).

Lần đo này cho model thấy cả tool xoá, khác với `settings.json`, để đo đủ 4 tool. Server vẫn chỉ đọc.

### Vòng lặp tool use

[agent/](agent/README.md) nối server này với Messages API: trả `tool_result` đúng id, gộp kết quả song song, `tool_choice` auto hoặc none, strict. Đã chạy với model local; phần strict của Claude mới kiểm bằng API giả.

### Token

- [mcp.json](mcp.json) chỉ ghi `${SPECPILOT_DB_TOKEN}`, giá trị thật nằm trong biến môi trường. Server dùng nó làm mật khẩu database H2.
- Thiếu token thì server dừng ngay ([TokenCheck.java](src/main/java/com/example/specpilot/TokenCheck.java)). Nó chỉ kiểm có token hay không: H2 trong bộ nhớ được tạo mới mỗi lần chạy, nên bài này không chứng minh việc xác thực.
- `run.sh` quét token trong cấu hình, log, trace và transcript của các phiên Claude Code vừa chạy. Trước đó nó gài token vào một file tạm để chắc rằng bộ quét tìm ra được.
- File trace gốc `logs/*.raw.jsonl` có được quét nhưng không commit, vì chứa đường dẫn trên máy cá nhân. Chạy lại `run.sh` sẽ sinh ra.

## Cách chạy

Cần Java từ 17, Claude Code đã đăng nhập, `jq`, `openssl`. Lần build đầu cần mạng để tải thư viện.

```bash
cd T03
sh mvnw -q package   # build và chạy test
bash run.sh          # ghi logs/ và RESULT.md
python3 evals/run.py # đo chọn tool, ghi evals/RESULT.md
```

Đổi model: `MODEL=opus bash run.sh`. Kết quả lần chạy gần nhất ở [RESULT.md](RESULT.md), do script sinh từ log.

| Log | Đường thử |
|---|---|
| [01](logs/01-goi-thang-server.log) | Gọi thẳng server, không qua host và model |
| [02](logs/02-host-allow.log) | Tool trong `allow` |
| [03](logs/03-host-ask.log) | Tool trong `ask`, không có người duyệt |
| [04](logs/04-host-deny.log) | Yêu cầu xoá khi có luật `deny` |
| [05](logs/05-bo-deny-server-chan.log) | Yêu cầu xoá khi host cấu hình sai: bỏ `deny`, cho phép luôn tool xoá |
| [06](logs/06-server-bat-ghi-host-chan.log) | Yêu cầu xoá khi server cấu hình sai: bật quyền ghi, host vẫn `deny` |

Thử tay để thấy hộp thoại hỏi quyền của luật `ask`:

```bash
export SPECPILOT_DB_TOKEN="$(openssl rand -hex 24)"
claude --tools "" --setting-sources "" --settings settings.json --mcp-config mcp.json --strict-mcp-config
```

`--tools ""` tắt Bash và các tool có sẵn, để model không đọc được token trong biến môi trường.

Rồi gõ `Cho tôi xem 2 dòng dữ liệu đầu tiên của bảng orders.`

## Giới hạn

- Luật `deny` làm model không thấy tool, nên log 04 và 06 không có lời gọi xoá nào bị từ chối. Log có lời gọi bị từ chối là 01, 03 và 05.
- Mỗi câu hỏi qua model chạy 1 lần. Việc chặn không phụ thuộc model, nhưng model có thể chọn cách gọi khác ở lần sau và làm một dòng kiểm tra báo SAI.
- Bộ đo chọn tool nhỏ, dùng dữ liệu mẫu 3 bảng, câu hỏi và nhãn do AI soạn, chỉ chạy một model. Nó chỉ chấm lời gọi đầu tiên, không chấm cả chuỗi gọi.
- Khoá idempotency nằm trong bộ nhớ server, mất khi khởi động lại, và do model tự đặt. Database thật cần lưu khoá cùng transaction với lệnh xoá.
- Chế độ chỉ đọc là một cờ trong code. Ai sửa được `mcp.json` thì tắt được. Database thật cần thêm tài khoản chỉ có quyền `SELECT`; bài này chưa làm lớp đó.
- Bộ quét chỉ tìm token nguyên văn, không tìm bản đã mã hoá (ví dụ base64).
- `--tools ""` tắt Bash. Nếu bật, model có thể đọc biến môi trường hoặc gọi database bằng đường khác, và luật cho tool MCP không chặn được.
- Dữ liệu do `db_sample_rows` trả về là input không tin cậy: một ô dữ liệu có thể chứa câu lệnh nhắm vào model. Bài này chưa thử ca đó.
- Chạy qua stdio nên không có đăng nhập từng người. Chuyển sang Streamable HTTP thì cần OAuth, và server không được chuyển tiếp token của người dùng sang dịch vụ khác.

## Dùng lại cho project

- `settings.json` là mẫu phần `permissions` cho `.claude/settings.json` của harness: tool đọc cấu trúc để allow, đọc dữ liệu để ask, ghi hoặc xoá để deny.
- `mcp.json` là mẫu khai token bằng `${TÊN_BIẾN}` cho `.mcp.json`.
- Hàm `has_token` trong `run.sh` dùng để quét log của harness trước khi commit.

## Điều học được

- **Ai quyết định quyền:** Model chỉ đề xuất lời gọi, còn host và server quyết định có chạy hay không. Ở log 05, luật deny đã bị bỏ và model gọi xoá thật, nhưng server đang ở chế độ chỉ đọc nên từ chối.
- **Vì sao cần hai lớp chặn:** Luật trong `settings.json` chỉ có tác dụng với lời gọi đi qua Claude Code. Gọi thẳng server (log 01) thì không qua luật đó, nên server phải tự chặn. Ngược lại, nếu server lỡ bật quyền ghi thì luật deny ở host vẫn giấu tool xoá khỏi model (log 06).
- **Ask khác deny:** Với ask, model vẫn thấy và gọi được tool, nhưng phải chờ người duyệt; không có ai duyệt thì bị từ chối (log 03). Với deny cả tool, model không thấy tool nên không gọi được, phiên vẫn chạy tiếp (log 04).
- **Chỉ đọc chưa chắc là an toàn:** `db_sample_rows` không sửa gì nhưng trả về dữ liệu thật trong bảng, có thể có tên và email khách hàng. Vì vậy tool này để ask, còn tool chỉ xem cấu trúc bảng thì để allow.
- **Khi dùng database thật:** Lớp cần thêm trước là tài khoản database chỉ có quyền `SELECT`. Chế độ chỉ đọc hiện tại chỉ là một cờ cấu hình, tắt cờ hoặc code có lỗi là xoá được. Tài khoản chỉ đọc thì database vẫn từ chối.
